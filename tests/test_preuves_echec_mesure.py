"""preuves.sh dit aussi l'échec d'aide et de Renovate (issue #706).

Défaut : preuves.sh n'envoyait que des succès. Le 30/12, dailyaidecheck.service a échoué à 07:24Z ; Gatus a gardé
l'ancien vert, puis la mesure a disparu à un rechargement et l'objectif est devenu « sans mesure » au lieu de rouge.
Même chose pour Renovate depuis le 25/12 (PR ouvertes depuis plus de 7 jours).

Le test joue les deux blocs du vrai script avec un faux pointeur et un faux curl : succès = true, échec mesuré = false,
lecture impossible = rien (une panne de réseau n'est pas un échec du module).
"""
import datetime
import json
import os
import re
import subprocess
import time

import pytest

from conftest import RACINE

SCRIPT = "roles/gatus_preuves/templates/preuves.sh.j2"
AIDE = "/var/lib/empire-ia/aide_dernier.json"


def _bloc(texte, debut, fin):
    i = texte.index(debut)
    return texte[i:texte.index(fin, i)]


def _jouer(tmp_path, debut, fin):
    """Joue les fonctions du script puis un seul bloc ; rend les pointages envoyés."""
    with open(os.path.join(RACINE, SCRIPT), encoding="utf-8") as f:
        texte = f.read()
    fonctions = "\n".join(l for l in texte.splitlines() if re.match(r"[A-Z]\(\) \{", l))
    script = fonctions + "\n" + _bloc(texte, debut, fin) + "\n"
    script = "\n".join(l for l in script.splitlines() if not l.startswith("{%")) + "\n"

    journal = tmp_path / "pointages"
    pointeur = tmp_path / "pointeur.sh"
    pointeur.write_text('echo "$1 $2" >> "%s"\n' % journal, encoding="utf-8")
    jeton = tmp_path / "jeton"
    jeton.write_text("faux", encoding="utf-8")
    valeurs = {"gatus_pointeur": str(pointeur), "renovate_jeton_fichier": str(jeton),
               "renovate_depot": "essai/essai", "renovate_tableau": "2"}
    script = re.sub(r"\{\{ (\w+) \}\}", lambda m: valeurs[m.group(1)], script)
    script = script.replace(AIDE, str(tmp_path / "aide.json"))

    faux = tmp_path / "bin"
    faux.mkdir()
    curl = faux / "curl"
    curl.write_text('#!/bin/sh\ncase "$*" in\n  *pulls*) cat "%s" ;;\n  *) cat "%s" ;;\nesac\n'
                    % (tmp_path / "prs.json", tmp_path / "tableau.json"), encoding="utf-8")
    curl.chmod(0o755)
    env = dict(os.environ, PATH="%s:%s" % (faux, os.environ["PATH"]))
    subprocess.run(["sh", "-c", script], env=env, capture_output=True, text=True, timeout=60, check=False)
    return journal.read_text(encoding="utf-8").splitlines() if journal.exists() else []


@pytest.mark.parametrize("resultat, age_h, attendu", [
    ("success", 1, ["preuve-aide-rapport true"]),
    ("exit-code", 1, ["preuve-aide-rapport false"]),
    ("success", 40, ["preuve-aide-rapport false"]),
])
def test_aide_dit_son_resultat(tmp_path, resultat, age_h, attendu):
    (tmp_path / "aide.json").write_text(
        json.dumps({"resultat": resultat, "fin_epoch": time.time() - age_h * 3600}), encoding="utf-8")
    assert _jouer(tmp_path, "# aide :", "# models.dev") == attendu


def test_aide_illisible_ne_dit_rien(tmp_path):
    assert _jouer(tmp_path, "# aide :", "# models.dev") == []


def _il_y_a(**ecart):
    d = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(**ecart)
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.mark.parametrize("tableau_h, pr_jours, attendu", [
    (1, 2, ["preuve-renovate-tableau true"]),
    (1, 9, ["preuve-renovate-tableau false"]),
    (30, 2, ["preuve-renovate-tableau false"]),
])
def test_renovate_dit_son_resultat(tmp_path, tableau_h, pr_jours, attendu):
    (tmp_path / "tableau.json").write_text(json.dumps({"updated_at": _il_y_a(hours=tableau_h)}), encoding="utf-8")
    (tmp_path / "prs.json").write_text(
        json.dumps([{"user": {"login": "renovate[bot]"}, "created_at": _il_y_a(days=pr_jours)}]), encoding="utf-8")
    assert _jouer(tmp_path, "# Renovate (fiche 98", "{% endif %}") == attendu


def test_renovate_github_injoignable_ne_dit_rien(tmp_path):
    assert _jouer(tmp_path, "# Renovate (fiche 98", "{% endif %}") == []
