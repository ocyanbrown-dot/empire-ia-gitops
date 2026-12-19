#!/usr/bin/env python3
"""[R-15] Garde par rôle touché (Ocyan 18/12 18:55 ET, « on l'aurait vue venir ») : chaque rôle qu'une PR touche a sa
base d'erreurs connues docs/erreurs_connues/<rôle>.md avec au moins une panne remplie (modèle MODELE.md).
Usage : liste des fichiers changés sur l'entrée standard, racine du dépôt en argument (défaut : .)."""
import os
import re
import sys

LIGNE = re.compile(r"^\|\s*\d+\s*\|\s*[^|\s][^|]*\|")


def fautes(racine, changes):
    roles = sorted({f.split("/")[1] for f in changes if f.startswith("roles/") and f.count("/") >= 2})
    out = []
    for r in roles:
        if not os.path.isdir(os.path.join(racine, "roles", r)):
            continue  # rôle supprimé par la PR
        f = os.path.join(racine, "docs/erreurs_connues", r + ".md")
        if not os.path.isfile(f):
            out.append("rôle %s : docs/erreurs_connues/%s.md absent (pannes connues lues avant de toucher le rôle)" % (r, r))
        elif not any(LIGNE.match(l) for l in open(f, encoding="utf-8")):
            out.append("rôle %s : docs/erreurs_connues/%s.md vide (aucune panne remplie)" % (r, r))
    return out


def main(argv):
    racine = argv[1] if len(argv) > 1 else "."
    changes = [l.strip() for l in sys.stdin if l.strip()]
    f = fautes(racine, changes)
    for m in f:
        print("::error title=pannes connues [R-15]::%s" % m)
    return 1 if f else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
