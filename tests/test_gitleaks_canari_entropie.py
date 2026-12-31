"""Canari de gitleaks : le faux jeton doit toujours être un jeton que gitleaks refuse (issue #1007).

La règle officielle aws-access-token (gitleaks/gitleaks, cmd/generate/config/rules/aws.go) demande une entropie
supérieure à 3 ; en dessous, gitleaks ignore le jeton exprès. Rouge sur main : le tirage permettait les répétitions, donc
un jeton ignoré et un canari à 0 alors que gitleaks marche. Le test prend le pire tirage permis par la tâche."""
import math
import os
import re
from collections import Counter

import jinja2
import yaml

from conftest import RACINE

REGLE = re.compile(r"^AKIA[A-Z2-7]{16}$")
ENTROPIE_GITLEAKS = 3


def entropie(texte):
    n = len(texte)
    return -sum(c / n * math.log2(c / n) for c in Counter(texte).values())


def modele_du_jeton():
    with open(os.path.join(RACINE, "roles/etat_runtime/tasks/canari.yml"), encoding="utf-8") as f:
        corps = yaml.safe_load(f)[0]["block"]
    return [t["ansible.builtin.copy"]["content"] for t in corps
            if "canari.env" in str(t.get("ansible.builtin.copy", {}))][0]


def tirer(ordre):
    env = jinja2.Environment()
    env.filters["shuffle"] = ordre
    # Pire tirage permis par le lookup password : 16 fois la même lettre.
    env.globals["lookup"] = lambda *a, length=20, **k: "A" * length
    return env.from_string(modele_du_jeton()).render().split(" = ")[1].strip()


def test_le_pire_tirage_reste_au_dessus_du_seuil_de_gitleaks():
    # Ordre alphabétique : garde A, K et I, déjà dans « AKIA », donc le plus de répétitions possible.
    for ordre in (list, lambda lettres: list(reversed(lettres))):
        jeton = tirer(ordre)
        assert REGLE.match(jeton), jeton
        assert entropie(jeton) > ENTROPIE_GITLEAKS, (jeton, entropie(jeton))
