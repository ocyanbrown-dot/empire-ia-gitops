#!/usr/bin/env python3
"""Issue #37 point d : liste chaque adresse IPv4 écrite dans la config du dépôt, pour policy/maillage (Conftest).

Colle seulement : la décision (adresse publique refusée) est dans policy/maillage/ip_publique.rego.
  ci/maillage_adresses.py --sortie adresses.json [--fautif DOSSIER]
--fautif écrit un échantillon volontairement fautif (adresse publique) que Conftest doit refuser (ci/verifs.sh refuse).
"""
import argparse
import glob
import json
import os
import re

IP = re.compile(r"(?<![\d.])((?:\d{1,3}\.){3}\d{1,3})(?![\d.])")
COMMENTAIRE = re.compile(r"(^|\s)#.*$|\{#.*?#\}")
MOTIFS = ["site.yml", "group_vars/**/*", "host_vars/**/*", "inventory/**/*", "nomad/**/*", "roles/**/*"]


def fichiers(choisis=None):
    if choisis:  # [R-28] : seulement les fichiers changés que la barrière lui passe
        yield from (f for f in choisis if os.path.isfile(f))
        return
    vus = set()
    for m in MOTIFS:
        for f in glob.glob(m, recursive=True):
            if os.path.isfile(f) and f not in vus:
                vus.add(f)
                yield f


def adresses(choisis=None):
    for f in sorted(fichiers(choisis)):
        try:
            lignes = open(f, encoding="utf-8").read().splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        for n, ligne in enumerate(lignes, 1):
            for ip in IP.findall(COMMENTAIRE.sub("", ligne)):
                if all(int(o) <= 255 for o in ip.split(".")):
                    yield {"fichier": f, "ligne": n, "ip": ip}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sortie", required=True)
    p.add_argument("--fautif")
    p.add_argument("fichiers", nargs="*")
    a = p.parse_args()
    trouvees = list(adresses(a.fichiers))
    with open(a.sortie, "w", encoding="utf-8") as s:
        json.dump({"adresses": trouvees}, s, ensure_ascii=False, indent=1)
    print("ADRESSES %d adresses IPv4 lues dans la config" % len(trouvees))
    if a.fautif:
        os.makedirs(a.fautif, exist_ok=True)
        with open(os.path.join(a.fautif, "ip_publique.json"), "w", encoding="utf-8") as s:
            json.dump({"adresses": [{"fichier": "group_vars/all.yml", "ligne": 1, "ip": "203.0.113.10"}]}, s)
        with open(os.path.join(a.fautif, "ip_publique.attendu"), "w", encoding="utf-8") as s:
            s.write("policy/maillage\nadresse publique 203.0.113.10\n")


if __name__ == "__main__":
    main()
