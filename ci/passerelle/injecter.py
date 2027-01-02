#!/usr/bin/env python3
"""Route naturelle universelle (issue #1102, fiche 588) : chaque tâche Nomad reçoit d'office le bloc « passerelle »
— identité de charge signée par Nomad + variables SDK standard — sans éditer ~90 jobs à la main.

Mécanisme (DRY, un seul endroit à maintenir) :
  - LE bloc canonique n'est écrit qu'UNE fois dans le dépôt, dans la tâche de référence session-commande.nomad.hcl.
    Cet outil l'EXTRAIT de là et l'INJECTE à l'identique dans chaque `task "…" { … }` de nomad/jobs/*.nomad.hcl qui
    ne l'a pas encore. Si le bloc de référence change un jour, l'injecteur propage le nouveau partout.
  - Insertion ROBUSTE : le bloc est posé juste APRÈS la ligne d'ouverture `task "x" {` (repérée par une regex fiable,
    jamais à l'intérieur d'un heredoc). On ne compte pas les accolades pour trouver la fin de la tâche : certaines
    tâches ont des heredocs (YAML, shell) aux accolades déséquilibrées qui fausseraient ce comptage.
  - Idempotent / sans doublon : on ne pose rien si la tâche a déjà l'identité passerelle OU un template
    secrets/passerelle.env (Nomad refuse deux templates de même destination). La portée « tâche » est délimitée
    d'une ligne `task` à la suivante (robuste aux accolades).
  - La porte (porte-litellm:porte-litellm) est exclue : lui donner ANTHROPIC_BASE_URL la ferait tourner en rond.
  - DIFFERE : tâches d'un service LIVE dont la route LLM propre serait écrasée — migration après vérif live.

Usage :
  injecter.py verifier [--racine R]            classe les tâches non conformes : à injecter / différées / partielles ;
                                               sortie 1 s'il reste des tâches à injecter.
  injecter.py ecrire [--racine R] [--tout]     pose le bloc dans chaque tâche « à injecter » (hors DIFFERE sauf --tout).
                                               [--seulement f.nomad.hcl …] limite à ces fichiers.

Le garde strict et universel reste tests/test_route_naturelle.py::test_chaque_tache_recoit_jeton_et_variables.
"""
import argparse
import glob
import os
import re
import sys

REFERENCE = "nomad/jobs/session-commande.nomad.hcl"
MARQUEUR = 'name        = "passerelle"'
# Un template passerelle déjà présent (même partiel/ancien) : y réinjecter ferait deux templates de même destination,
# que Nomad refuse (« same destination »). On ne pose le bloc que si la tâche n'a NI l'identité NI ce template.
MARQUEUR_TMPL = 'destination = "secrets/passerelle.env"'
PORTES = {"porte-litellm.nomad.hcl:porte-litellm"}

# Les morceaux que le garde universel exige de chaque tâche conforme.
EXIGES = (
    'name        = "passerelle"',
    'aud         = ["empire-passerelle"]',
    "env         = true",
    "file        = true",
    'OPENAI_API_KEY={{ env "NOMAD_TOKEN_passerelle" }}',
    'ANTHROPIC_AUTH_TOKEN={{ env "NOMAD_TOKEN_passerelle" }}',
    "OPENAI_BASE_URL={{ .openai_base_url }}",
    "ANTHROPIC_BASE_URL={{ .anthropic_base_url }}",
    'nomadVarExists "nomad/jobs"',
)

# Tâches d'un service live qu'on ne migre pas en aveugle : honcho api/deriver appellent leur modèle via une route
# propre (config.toml [llm] -> tunnel /claude 172.20.0.1:15799, PAS la passerelle) et honcho fait primer env > toml.
# Le risque est dans un FICHIER MONTÉ, invisible du HCL : injecter ANTHROPIC_AUTH_TOKEN=<jeton nomad> enverrait un jeton
# Nomad à une route qui attend la vraie clé -> 403. À migrer quand la passerelle servira cette route (vérif live tour).
DIFFERE = {
    "honcho.nomad.hcl:api": "route LLM propre (config.toml /claude), env>toml -> jeton nomad casserait l'auth live",
    "honcho.nomad.hcl:deriver": "route LLM propre (config.toml /claude), env>toml -> jeton nomad casserait l'auth live",
}

_RE_TASK = re.compile(r'^(\s*)task "([^"]+)" \{\s*$', re.M)


def _racine_defaut():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _regions(texte):
    """(nom, fin_ligne_ouverture, fin_region) pour chaque tâche. fin_ligne_ouverture = index juste après la ligne
    `task "x" {` (point d'insertion, au tout début du corps). fin_region = début de la ligne `task` suivante, ou fin du
    texte : borne robuste aux heredocs pour savoir ce que contient déjà la tâche (sans compter les accolades)."""
    ms = list(_RE_TASK.finditer(texte))
    out = []
    for k, m in enumerate(ms):
        fin = ms[k + 1].start() if k + 1 < len(ms) else len(texte)
        out.append((m.group(2), m.end(), fin))
    return out


def bloc_reference(racine):
    """Extrait, de la tâche de référence, le bloc identity « passerelle » + le template secrets/passerelle.env (à
    l'identique, indentation 6 espaces comprise)."""
    texte = open(os.path.join(racine, REFERENCE), encoding="utf-8").read()
    pos = texte.index(MARQUEUR)
    debut_id = texte.rfind("identity {", 0, pos)          # le `identity {` qui porte le marqueur
    debut = texte.rfind("\n", 0, debut_id) + 1            # début de sa ligne (indentation comprise)
    tmpl = texte.index("template {", pos)                 # le template passerelle qui suit
    niveau, i = 1, texte.index("{", tmpl) + 1
    while niveau and i < len(texte):
        niveau += {"{": 1, "}": -1}.get(texte[i], 0)
        i += 1
    fin = texte.find("\n", i)
    fin = fin if fin != -1 else len(texte)
    return texte[debut:fin].rstrip("\n")


def _deja(region_texte):
    """La tâche a-t-elle déjà un morceau passerelle (identité ou template) ? Si oui, on n'y touche pas (anti-doublon)."""
    return MARQUEUR in region_texte or MARQUEUR_TMPL in region_texte


def injecter_texte(texte, bloc, base, exclus):
    """Insère `bloc` juste après la ligne d'ouverture de chaque tâche qui n'a ni identité ni template passerelle et
    n'est pas exclue. De la dernière tâche vers la première pour garder les index valides. Retourne (texte, [noms])."""
    touches = []
    for nom, ins, fin in sorted(_regions(texte), key=lambda r: -r[1]):
        if f"{base}:{nom}" in exclus or _deja(texte[ins:fin]):
            continue
        texte = texte[:ins] + "\n" + bloc + texte[ins:]
        touches.append(nom)
    return texte, list(reversed(touches))


def _conforme(region_texte):
    """Vrai si la tâche porte le bloc passerelle COMPLET (mêmes morceaux que le garde universel)."""
    return all(x in region_texte for x in EXIGES)


def _etat(racine):
    """Classe chaque tâche non conforme (hors portes) : 'a_injecter' (aucun morceau passerelle) ; 'partiel' (un bloc
    passerelle présent mais incomplet, ex. vieux gabarit à réconcilier — l'injecteur add-only n'y touche pas)."""
    a_injecter, partiel = set(), set()
    for ch in sorted(glob.glob(os.path.join(racine, "nomad/jobs/*.nomad.hcl"))):
        texte = open(ch, encoding="utf-8").read()
        base = os.path.basename(ch)
        for nom, ins, fin in _regions(texte):
            cle, region = f"{base}:{nom}", texte[ins:fin]
            if cle in PORTES or _conforme(region):
                continue
            (partiel if _deja(region) else a_injecter).add(cle)
    return a_injecter, partiel


def cmd_verifier(racine):
    a_injecter, partiel = _etat(racine)
    reste = sorted(a_injecter - set(DIFFERE))
    differe = sorted(a_injecter & set(DIFFERE))
    if reste:
        print("Tâches SANS bloc (l'injecteur les poserait) :")
        for k in reste:
            print("  -", k)
    if differe:
        print("Tâches DIFFÉRÉES (migration live à part, n'échoue pas ce garde) :")
        for k in differe:
            print(f"  - {k}  # {DIFFERE[k]}")
    if partiel:
        print("Tâches PARTIELLES (un vieux bloc à réconcilier à la main, add-only ne le fait pas) :")
        for k in sorted(partiel):
            print("  -", k)
    if not (reste or differe or partiel):
        print("Toutes les tâches portent le bloc passerelle complet.")
    return 1 if reste else 0


def cmd_ecrire(racine, tout, seulement):
    bloc = bloc_reference(racine)
    exclus = set(PORTES) if tout else set(PORTES) | set(DIFFERE)
    jobs = ([os.path.join(racine, "nomad/jobs", f) for f in seulement] if seulement
            else sorted(glob.glob(os.path.join(racine, "nomad/jobs/*.nomad.hcl"))))
    total = 0
    for ch in jobs:
        texte = open(ch, encoding="utf-8").read()
        nouveau, touches = injecter_texte(texte, bloc, os.path.basename(ch), exclus)
        if touches:
            open(ch, "w", encoding="utf-8").write(nouveau)
            print(f"{os.path.basename(ch)}: {len(touches)} tâche(s) -> {', '.join(touches)}")
            total += len(touches)
    print(f"Total tâches injectées : {total}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Injecteur du bloc passerelle (route naturelle universelle).")
    sous = p.add_subparsers(dest="cmd", required=True)
    pv = sous.add_parser("verifier")
    pv.add_argument("--racine", default=_racine_defaut())
    pe = sous.add_parser("ecrire")
    pe.add_argument("--racine", default=_racine_defaut())
    pe.add_argument("--tout", action="store_true", help="inclure aussi les tâches DIFFÉRÉES")
    pe.add_argument("--seulement", nargs="*", help="limiter à ces fichiers de nomad/jobs")
    a = p.parse_args(argv)
    return cmd_verifier(a.racine) if a.cmd == "verifier" else cmd_ecrire(a.racine, a.tout, a.seulement)


if __name__ == "__main__":
    sys.exit(main())
