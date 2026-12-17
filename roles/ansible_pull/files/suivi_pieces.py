#!/usr/bin/env python3
"""Chaque pièce maison retirée : remplacée par quel module officiel, à quel niveau de la charte, ou TROU.

Ocyan 17/12 15:41 UTC (docs/RAPPELS.md) : « il faudra éventuellement regarder chaque module homemade qui a été supprimé
pour voir si un module l'a bel et bien remplacé ou non ». Et 15:22 : « bien remplacer pour ne pas juste supprimer sans suite ».

Colle seulement. Lit à chaque passage d'ansible-pull (appelé par compte_modules.py) :
  - etat/pieces_maison.md : l'inventaire du lot zéro maison (une ligne par pièce, son statut avant retrait) ;
  - la section « Pièces retirées hors inventaire » de docs/PIECES_MAISON.md : pièces retirées après l'inventaire
    (ex. scripts/evolution.py, ADR 0010), qui tournaient par une unité ; elles s'ajoutent comme « active » ;
  - docs/PIECES_MAISON.md du clone : motif de la pièce -> module officiel -> sonde Gatus du remplaçant ;
  - Gatus et etat/slo_modules.json : le niveau du remplaçant selon la charte (fonction niveau() de compte_modules.py).
Écrit etat/pieces_maison_suivi.md et pieces_maison_suivi.json. Règle : une pièce qui tournait (statut « active »)
est REMPLACÉE seulement si son remplaçant est au niveau 5 EN SERVICE ; à 4 RÉPOND elle est « remplaçant RÉPOND,
pas EN SERVICE » ; en dessous, ou sans remplaçant désigné, c'est un TROU.

  suivi_pieces.py --tester   essai sans réseau ; imprime SUIVI_OK
"""
import fnmatch
import json
import os
import re
import sys

HOME = os.path.expanduser("~")
ETAT = os.path.join(HOME, "empire-ia", "etat")
DOC = os.path.join(HOME, ".cache", "empire-ia-gitops", "docs", "PIECES_MAISON.md")


def lignes_tableau(texte):
    for l in texte.splitlines():
        l = l.strip()
        if l.startswith("|") and not re.match(r"^\|[-| ]+\|$", l):
            yield [c.strip() for c in l.strip("|").split("|")]


HORS_INVENTAIRE = "## Pièces retirées hors inventaire"


def motifs(texte_doc):
    """[(motif, module, sonde)] dans l'ordre : le premier motif qui correspond gagne."""
    out = []
    for c in lignes_tableau(texte_doc.split(HORS_INVENTAIRE)[0]):
        if len(c) >= 4 and c[0].startswith("`"):
            out.append((c[0].strip("`"), c[2], c[3]))
    return out


def hors_inventaire(texte_doc):
    """[(machine, pièce, « active », ce qu'elle faisait)] : retirées après l'inventaire alors qu'une unité les lançait."""
    if HORS_INVENTAIRE not in texte_doc:
        return []
    section = texte_doc.split(HORS_INVENTAIRE, 1)[1].split("\n## ", 1)[0]
    return [(c[0], c[1].strip("`"), "active", c[2]) for c in lignes_tableau(section)
            if len(c) >= 3 and c[0] != "machine"]


def pieces(texte_etat):
    """[(machine, pièce, statut, ce qu'elle faisait)] de etat/pieces_maison.md."""
    out, machine = [], "?"
    for l in texte_etat.splitlines():
        m = re.match(r"##\s+(\S+)", l)
        if m:
            machine = m.group(1)
        if l.startswith("| ") and not l.startswith("| pièce"):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            if len(c) >= 4 and not set(c[0]) <= set("-"):
                out.append((machine, c[0], c[1], c[3]))
    return out


def niveau_remplacant(sonde, vert, slo, niveau):
    """Niveau charte du module qui porte cette sonde ; sinon niveau déduit de la sonde seule."""
    if not sonde or sonde == "-":
        return None, "aucune sonde désignée"
    # un module décidé passe avant un doublon non décidé qui porte la même clé (ex. DSPy l07 et DSPy + GEPA)
    for m in sorted(slo.get("modules", []), key=lambda m: m.get("decision") != "décidé"):
        cles = [m.get("sonde_sante") or "", m.get("sonde_slo") or "", m.get("cle_sonde") or ""]
        if any(c and len(c) >= 4 and (c == sonde or c in sonde or sonde in c) for c in cles):
            nv, pourquoi = niveau(m, vert)
            return nv, "%s : %s" % (m["module"], pourquoi)
    trouvees = [n for n in vert if sonde in n]
    if not trouvees:
        return "1 DÉCIDÉ", "sonde %s absente de Gatus" % sonde
    if any(vert[n] for n in trouvees):
        return "4 RÉPOND", "sonde %s verte, aucune fiche de la charte" % sonde
    return "1 DÉCIDÉ", "sonde %s rouge" % sonde


def suivre(texte_etat, texte_doc, vert, slo, niveau, quand):
    regles = motifs(texte_doc)
    rangs, detail = {"REMPLACÉE": 0, "RÉPOND": 0, "TROU": 0, "SANS OBJET": 0}, []
    declarees = hors_inventaire(texte_doc)
    vues = {(m, os.path.basename(p.split(" ")[0])) for m, p, _, _ in declarees}
    toutes = [x for x in pieces(texte_etat) if (x[0], os.path.basename(x[1].split(" ")[0])) not in vues] + declarees
    for machine, piece, statut, faisait in toutes:
        nom = os.path.basename(piece.split(" ")[0])
        module, sonde = "à désigner", "-"
        for motif, mod, sd in regles:
            if fnmatch.fnmatch(nom, motif):
                module, sonde = mod, sd
                break
        if statut != "active":
            verdict, raison = "SANS OBJET", "ne tournait pas (%s)" % statut
        elif module.startswith("aucun"):
            verdict, raison = "SANS OBJET", module
        elif module == "à désigner":
            verdict, raison = "TROU", "aucun module officiel désigné"
        else:
            nv, raison = niveau_remplacant(sonde, vert, slo, niveau)
            if nv == "5 EN SERVICE":
                verdict = "REMPLACÉE"
            elif nv in ("4 RÉPOND", "DÉGRADÉ"):
                verdict = "RÉPOND"
            else:
                verdict = "TROU"
            raison = "%s (%s)" % (nv or "aucun niveau", raison)
        rangs[verdict] += 1
        detail.append((verdict, machine, piece, faisait, module, raison))
    ordre = {"TROU": 0, "RÉPOND": 1, "REMPLACÉE": 2, "SANS OBJET": 3}
    detail.sort(key=lambda d: (ordre[d[0]], d[1], d[2]))
    l = ["SUIVI DES PIÈCES MAISON RETIRÉES (%s) : remplacée par un module officiel EN SERVICE, ou TROU" % quand,
         "%d TROU ; %d remplaçant RÉPOND sans être EN SERVICE ; %d REMPLACÉE (remplaçant EN SERVICE) ; %d sans objet" % (
             rangs["TROU"], rangs["RÉPOND"], rangs["REMPLACÉE"], rangs["SANS OBJET"]),
         "Règle (docs/RAPPELS.md, Ocyan 17/12) : rien n'est retiré sans suite ; chaque TROU devient un lot.", "",
         "| verdict | machine | pièce | ce qu'elle faisait | module officiel | niveau du remplaçant (charte) |",
         "|---|---|---|---|---|---|"]
    l += ["| %s | %s | %s | %s | %s | %s |" % d for d in detail if d[0] != "SANS OBJET"]
    l += ["", "Sans objet (copies, pièces qui ne tournaient pas, historique git) : %d lignes, détail dans pieces_maison.md." % rangs["SANS OBJET"]]
    return "\n".join(l) + "\n", dict(rangs, quand=quand)


def ecrire(sondes_vert, slo, niveau, quand):
    try:
        etat = open(os.path.join(ETAT, "pieces_maison.md"), encoding="utf-8").read()
        doc = open(DOC, encoding="utf-8").read()
    except OSError as e:
        return "SUIVI impossible : %s" % e
    texte, compte = suivre(etat, doc, sondes_vert, slo, niveau, quand)
    for nom, contenu in (("pieces_maison_suivi.md", texte), ("pieces_maison_suivi.json", json.dumps(compte, ensure_ascii=False) + "\n")):
        with open(os.path.join(ETAT, nom + ".tmp"), "w", encoding="utf-8") as f:
            f.write(contenu)
        os.replace(os.path.join(ETAT, nom + ".tmp"), os.path.join(ETAT, nom))
    return texte.splitlines()[1]


def tester():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from compte_modules import niveau
    doc = "| motif | x | y | z |\n|---|---|---|---|\n| `*.bak*` | copie | aucun : l'historique git | - |\n" \
          "| `backup*` | sauvegarde | restic | restic |\n| `publier*` | publication | flux Prefect reel | flux-reel |\n" \
          "| `alarme*` | alarmes | Gatus + ntfy | gatus |\n| `*` | ? | à désigner | - |\n" \
          "\n## Pièces retirées hors inventaire\n\n| machine | pièce | ce qu'elle faisait | unités retirées |\n|---|---|---|---|\n" \
          "| vps | `~/s/backup-tard.sh` | sauvegarde tardive | backup-tard.timer |\n| vps | `~/s/a.py.bak1` | copie | - |\n"
    etat = "## vps : 5\n\n| pièce | statut | pourquoi | ce qu'elle faisait | module | remplaçant |\n|---|---|---|---|---|---|\n" \
           "| ~/s/backup-mirror.sh | active | x | sauvegarde | restic | ? |\n| ~/s/publier_approuves.py | active | x | publication | p | ? |\n" \
           "| ~/s/alarme.py | active | x | alarmes | g | ? |\n| ~/s/truc.py | active | x | ? | ? | ? |\n" \
           "| ~/s/a.py.bak1 | fichier | x | copie | - | - |\n"
    vert = {"flux-reel": False, "gatus-sante": True}
    slo = {"modules": [{"numero": 1, "module": "Gatus", "decision": "décidé", "cle_sonde": "gatus", "sonde_sante": "gatus-sante", "sonde_slo": ""}]}
    texte, c = suivre(etat, doc, vert, slo, niveau, "m")
    ko = []
    # backup-tard.sh : déclarée hors inventaire, restic sans sonde -> TROU ; a.py.bak1 déclarée active mais copie -> sans objet
    if (c["TROU"], c["RÉPOND"], c["REMPLACÉE"], c["SANS OBJET"]) != (4, 1, 0, 1):
        ko.append("compte %r" % c)
    if "| TROU | vps | ~/s/truc.py |" not in texte or "| RÉPOND | vps | ~/s/alarme.py |" not in texte \
            or "| TROU | vps | ~/s/backup-tard.sh | sauvegarde tardive |" not in texte:
        ko.append("lignes")
    dspy = {"modules": [{"numero": 61, "module": "DSPy l07", "decision": "non décidé", "cle_sonde": "dspy"},
                        {"numero": 261, "module": "DSPy + GEPA", "decision": "décidé", "cle_sonde": "dspy"}]}
    if "DSPy + GEPA" not in (niveau_remplacant("dspy", {}, dspy, niveau)[1]):
        ko.append("le module décidé doit passer avant son doublon non décidé")
    print("SUIVI_OK" if not ko else "SUIVI_KO " + " ; ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    sys.exit(tester() if sys.argv[1:] == ["--tester"] else 0)
