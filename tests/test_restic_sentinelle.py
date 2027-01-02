"""268 restic — sentinelle du battement sauvegarde-restic (FOCUS point 6).

La sauvegarde ne pousse le battement Gatus qu'une fois par jour ; Gatus oublie la métrique à chaque
rechargement de conf.d, donc la série gatus_results_endpoint_success{name="sauvegarde-restic"} n'existe
que ~10 min/jour et le module 268 oscille (illisible le reste du temps). La sentinelle pousse l'état RÉEL
toutes les 5 min, lu dans l'état systemd local de restic-sauvegarde.service (aucun accès réseau ni dépôt) :
vert UNIQUEMENT si la dernière exécution a réussi (code 0) il y a moins de la fenêtre (26 h) ; rouge sinon,
y compris dès qu'une sauvegarde échoue — plus tôt que le battement 26 h de Gatus.
systemctl et curl sont remplacés par des faux sur le PATH ; date reste réel."""
import os
import shutil
import subprocess
from datetime import datetime, timedelta, timezone

import jinja2
import pytest

from conftest import RACINE

GABARIT = "roles/restic_sauvegarde/templates/restic-sentinelle.sh.j2"
VARS = {
    "restic_unite_sauvegarde": "restic-sauvegarde.service",
    "restic_sentinelle_periode_min": 5,
    "restic_sentinelle_fenetre_h": 26,
    "restic_gatus_url": "http://127.0.0.1:18090",
    "restic_gatus_groupe": "sauvegarde",
    "restic_gatus_nom": "sauvegarde-restic",
    # Ce test couvre le battement VPS seul (#268) : la branche portable (#601) est désactivée ici ; son propre
    # test est tests/test_restic_portable.py (sentinelle avec restic_portable_active=True).
    "restic_portable_active": False,
    # #268/#601 « rien d'invisible » : vars lues par le bloc textfile de la sentinelle (hors branche portable ici).
    # restic_textfile pointe un dossier absent : [ -w ] faux, le bloc ne fait rien (son écriture est prouvée par
    # tests/test_restic_textfile.py). Sans ces vars, StrictUndefined ferait échouer le rendu sur la tête.
    "restic_hote": "empire-ia-tour",
    "restic_textfile": "/tmp/essai-ne-pas-ecrire/empire_restic.prom",
    "restic_nb_vps": "/tmp/essai-restic-vps.nb",
}
FAUX_SYSTEMCTL = """#!/bin/bash
cat "$FAUX/show"
"""
FAUX_CURL = """#!/bin/bash
echo "$*" >> "$FAUX/appels"
"""


def _horodatage(heures):
    return (datetime.now(timezone.utc) - timedelta(hours=heures)).strftime("%Y-%m-%d %H:%M:%S UTC")


def jouer(tmp_path, result="success", code="0", age_h=1.0, sans_horodatage=False):
    if not shutil.which("bash") or not shutil.which("date"):
        pytest.skip("bash/date absents")
    texte = open(os.path.join(RACINE, GABARIT), encoding="utf-8").read()
    rendu = jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(texte).render(**VARS)
    script = tmp_path / "sentinelle.sh"
    script.write_text(rendu, encoding="utf-8")
    script.chmod(0o755)
    # La syntaxe du script rendu doit être bonne (comme le validate sh -n du rôle).
    assert subprocess.run(["sh", "-n", str(script)]).returncode == 0

    faux = tmp_path / "faux"
    binr = tmp_path / "bin"
    faux.mkdir()
    binr.mkdir()
    for nom, t in (("systemctl", FAUX_SYSTEMCTL), ("curl", FAUX_CURL)):
        (binr / nom).write_text(t)
        (binr / nom).chmod(0o755)
    ts = "" if sans_horodatage else _horodatage(age_h)
    (faux / "show").write_text(
        "Result=%s\nExecMainStatus=%s\nExecMainExitTimestamp=%s\n" % (result, code, ts), encoding="utf-8")
    e = dict(os.environ, PATH="%s:%s" % (binr, os.environ["PATH"]), FAUX=str(faux), GATUS_TOKEN="jeton-essai")
    r = subprocess.run(["bash", str(script)], capture_output=True, text=True, env=e)
    assert r.returncode == 0, r.stdout + r.stderr
    return (faux / "appels").read_text() if (faux / "appels").exists() else ""


def test_sauvegarde_fraiche_et_reussie_pousse_vrai(tmp_path):
    appels = jouer(tmp_path, result="success", code="0", age_h=1)
    assert "success=true" in appels
    assert "success=false" not in appels


def test_sauvegarde_trop_vieille_pousse_faux(tmp_path):
    # 30 h > fenêtre 26 h : la dernière sauvegarde est trop vieille → dead-man's-switch rouge.
    appels = jouer(tmp_path, result="success", code="0", age_h=30)
    assert "success=false" in appels


def test_derniere_sauvegarde_en_echec_pousse_faux_tout_de_suite(tmp_path):
    # Récente mais code != 0 : rouge immédiat, sans attendre le battement 26 h de Gatus.
    appels = jouer(tmp_path, result="exit-code", code="1", age_h=1)
    assert "success=false" in appels


def test_jamais_executee_pousse_faux(tmp_path):
    appels = jouer(tmp_path, sans_horodatage=True)
    assert "success=false" in appels
