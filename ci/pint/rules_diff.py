#!/usr/bin/env python3
"""Règles (enregistrement ou alerte) présentes dans la TÊTE mais pas dans la BASE.

Sert à ne jouer la vérification EN LIGNE promql/series de pint que sur ce qu'une PR a CHANGÉ — le sélecteur mort qu'on
vient d'introduire (ex : une adresse laissée périmée après un découplage) — et pas sur les sélecteurs déjà présents des
modules encore à déployer, dont les séries n'existent légitimement pas encore.

  rules_diff.py <base.yml> <tete.yml>   écrit sur stdout un document « groups: » avec les règles neuves/changées.

Chaque règle est comparée par son contenu entier (record/alert + expr + labels + for…) : un changement quelconque de
l'expression — donc d'un sélecteur — fait d'elle une règle « changée ». Base vide ou absente => toutes les règles de la
tête sont considérées neuves (repli prudent : on vérifie tout).
"""
import sys

import yaml


def _regles(chemin):
    """{signature canonique -> dict règle} pour un fichier de règles Prometheus rendu."""
    if not chemin:
        return {}
    with open(chemin, encoding="utf-8") as h:
        doc = yaml.safe_load(h) or {}
    out = {}
    for groupe in doc.get("groups", []) or []:
        for regle in groupe.get("rules", []) or []:
            sig = yaml.safe_dump(regle, sort_keys=True, allow_unicode=True)
            out[sig] = regle
    return out


def changees(base, tete):
    """Liste des règles de la tête dont la signature n'est pas dans la base."""
    avant = _regles(base)
    return [regle for sig, regle in _regles(tete).items() if sig not in avant]


def main(argv):
    if len(argv) < 3:
        print("usage : rules_diff.py <base.yml|''> <tete.yml>", file=sys.stderr)
        return 2
    neuves = changees(argv[1], argv[2])
    yaml.safe_dump({"groups": [{"name": "pint-regles-changees", "rules": neuves}]},
                   sys.stdout, sort_keys=False, allow_unicode=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
