#!/usr/bin/env python3
"""Chaque pièce maison retirée : remplacée par quel module officiel, à quel niveau de la charte, ou TROU.

Ocyan 17/12 15:41 UTC (docs/RAPPELS.md) : « il faudra éventuellement regarder chaque module homemade qui a été supprimé
pour voir si un module l'a bel et bien remplacé ou non ». Et 15:22 : « bien remplacer pour ne pas juste supprimer sans suite ».

Colle seulement. Lancé après chaque passage d'ansible-pull (gitops_compte, rôle ansible_pull). Lit :
  - etat/pieces_maison.md : l'inventaire du lot zéro maison (une ligne par pièce, son statut avant retrait) ;
  - docs/PIECES_MAISON.md du clone : motif de la pièce -> module officiel -> sonde Gatus du remplaçant ;
  - Gatus (sonde du remplaçant) et etat/slo_modules.json (sa fiche) ; son niveau est LU dans Prometheus
    (empire:module:niveau, recalculé toutes les 30 s, charte v2), jamais calculé ici. compte_modules.py, qui le
    calculait, est retiré le 19/12 (Ocyan 17:47Z).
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
import time
import urllib.request

HOME = os.path.expanduser("~")
ETAT = os.path.join(HOME, "empire-ia", "etat")
DOC = os.path.join(HOME, ".cache", "empire-ia-gitops", "docs", "PIECES_MAISON.md")
GATUS = "http://127.0.0.1:8090/api/v1/endpoints/statuses?page=1&pageSize=1000"
PROMETHEUS = os.environ.get("EMPIRE_PROMETHEUS", "http://100.64.0.2:9095")
NOMS = {1: "1 DÉCIDÉ", 2: "2 INSTALLÉ", 3: "3 DÉMARRÉ", 4: "4 RÉPOND", 4.5: "4.5 PROBATION EN SERVICE", 5: "5 EN SERVICE"}


def _lire_prometheus(q):
    url = "%s/api/v1/query?query=%s" % (PROMETHEUS, urllib.request.quote(q))
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.load(r)["data"]["result"]


def niveaux_prometheus(lire=None):
    """{numero: niveau 1 à 5, 4.5 = PROBATION EN SERVICE} lu dans empire:module:niveau ; DÉGRADÉ lu dans empire:module:degrade. {} si illisible."""
    lire = lire or _lire_prometheus
    try:
        out = {}
        for r in lire("empire:module:niveau"):
            out[str(r["metric"].get("numero"))] = float(r["value"][1])
        for r in lire("empire:module:degrade == 1"):
            out[str(r["metric"].get("numero"))] = "DÉGRADÉ"
        return out
    except Exception:  # noqa: BLE001 (Prometheus illisible : aucun niveau inventé)
        return {}


def niveau_lu(niveaux):
    """Fonction niveau(m, vert) pour suivre() : le niveau de Prometheus, ou ILLISIBLE (jamais calculé à côté)."""
    def niveau(m, vert):
        if m.get("decision") != "décidé":
            return "0 hors échelle", m.get("decision", "?")
        v = niveaux.get(str(m.get("numero")))
        if v is None:
            return "1 DÉCIDÉ", "niveau ILLISIBLE dans Prometheus (empire:module:niveau absent)"
        if v == "DÉGRADÉ":
            return "DÉGRADÉ", "lu dans Prometheus (empire:module:degrade)"
        return NOMS.get(v, "1 DÉCIDÉ"), "lu dans Prometheus (empire:module:niveau)"
    return niveau


def lignes_tableau(texte):
    for l in texte.splitlines():
        l = l.strip()
        if l.startswith("|") and not re.match(r"^\|[-| ]+\|$", l):
            yield [c.strip() for c in l.strip("|").split("|")]


def motifs(texte_doc):
    """[(motif, module, sonde)] dans l'ordre : le premier motif qui correspond gagne."""
    out = []
    for c in lignes_tableau(texte_doc):
        if len(c) >= 4 and c[0].startswith("`"):
            out.append((c[0].strip("`"), c[2], c[3]))
    return out


def retraits_depot(texte_doc):
    """[(machine, pièce, 'active', ce qu'elle faisait)] de la section « Retraits faits par le dépôt » du document."""
    out, dedans = [], False
    for l in texte_doc.splitlines():
        if l.startswith("## "):
            dedans = l.strip() == "## Retraits faits par le dépôt"
            continue
        if dedans and l.startswith("| ") and not l.startswith("| pièce"):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            if len(c) >= 3 and not set(c[0]) <= set("-"):
                out.append((c[1], c[0], "active", c[2]))
    return out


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
    # Nom exact d'abord : « sauvegarde-restic » contient « garde » (clé de GARDE CoVe), qui gagnait avant restic.
    for exact in (True, False):
        for m in slo.get("modules", []):
            cles = [m.get("sonde_sante") or "", m.get("sonde_slo") or "", m.get("cle_sonde") or ""]
            if any(c and len(c) >= 4 and (c == sonde if exact else (c in sonde or sonde in c)) for c in cles):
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
    declares = retraits_depot(texte_doc)
    cles = {(m, os.path.basename(p.split(" ")[0])) for m, p, _, _ in declares}
    liste = [x for x in pieces(texte_etat) if (x[0], os.path.basename(x[1].split(" ")[0])) not in cles] + declares
    for machine, piece, statut, faisait in liste:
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
    niveau = niveau_lu({"1": 4})
    doc = "| motif | x | y | z |\n|---|---|---|---|\n| `*.bak*` | copie | aucun : l'historique git | - |\n" \
          "| `backup*` | sauvegarde | restic | restic |\n| `publier*` | publication | flux Prefect reel | flux-reel |\n" \
          "| `alarme*` | alarmes | Gatus + ntfy | gatus |\n| `evolution*` | auto | DSPy + GEPA (pas installés) | - |\n" \
          "| `*` | ? | à désigner | - |\n\n## Retraits faits par le dépôt\n\n| pièce retirée | machine | ce qu'elle faisait | unités | décision |\n" \
          "|---|---|---|---|---|\n| ~/e/scripts/evolution.py | vps | auto-amélioration | evolution-traits.timer | ADR |\n"
    etat = "## vps : 5\n\n| pièce | statut | pourquoi | ce qu'elle faisait | module | remplaçant |\n|---|---|---|---|---|---|\n" \
           "| ~/s/backup-mirror.sh | active | x | sauvegarde | restic | ? |\n| ~/s/publier_approuves.py | active | x | publication | p | ? |\n" \
           "| ~/s/alarme.py | active | x | alarmes | g | ? |\n| ~/s/truc.py | active | x | ? | ? | ? |\n" \
           "| ~/s/a.py.bak1 | fichier | x | copie | - | - |\n| ~/e/scripts/evolution.py | fichier | x | auto | - | - |\n"
    vert = {"flux-reel": False, "gatus-sante": True}
    slo = {"modules": [{"numero": 1, "module": "Gatus", "decision": "décidé", "cle_sonde": "gatus", "sonde_sante": "gatus-sante", "sonde_slo": ""}]}
    texte, c = suivre(etat, doc, vert, slo, niveau, "m")
    ko = []
    if (c["TROU"], c["RÉPOND"], c["REMPLACÉE"], c["SANS OBJET"]) != (4, 1, 0, 1):
        ko.append("compte %r" % c)
    if "| TROU | vps | ~/s/truc.py |" not in texte or "| RÉPOND | vps | ~/s/alarme.py |" not in texte \
            or "| TROU | vps | ~/e/scripts/evolution.py |" not in texte:
        ko.append("lignes")
    print("SUIVI_OK" if not ko else "SUIVI_KO " + " ; ".join(ko))
    return 0 if not ko else 3


def releve():
    """Après chaque passage : sondes de Gatus, fiches, niveaux lus dans Prometheus -> etat/pieces_maison_suivi.md."""
    try:
        with urllib.request.urlopen(GATUS, timeout=15) as r:
            sondes = json.load(r)
        vert = {(e.get("name") or e.get("key")): bool((e.get("results") or [{}])[-1].get("success")) for e in sondes}
        slo = json.load(open(os.path.join(ETAT, "slo_modules.json"), encoding="utf-8"))
    except Exception as x:  # noqa: BLE001
        print("SUIVI impossible : %s" % x)
        return 1
    print(ecrire(vert, slo, niveau_lu(niveaux_prometheus()), time.strftime("%d/%m %H:%M")))
    return 0


if __name__ == "__main__":
    sys.exit(tester() if sys.argv[1:] == ["--tester"] else releve())
