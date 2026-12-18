"""Eau 18/12 : heartbeat-ame réveillait Hermes à chaque passage tant qu'une carte du plan-jour restait en retard
(12:30 et 13:00 ET, rien de nouveau, VPS 34 % et 40 % à :02). Une carte déjà vue en retard ne réveille plus ;
seule une hausse du nombre de cartes en retard réveille, et la règle des 3 h ramène le reste."""
import json
import os
import subprocess
from pathlib import Path

FILTRE = Path(__file__).resolve().parent.parent / "roles/production_flux/files/hermes/gate_heartbeat.sh"
DEBUT = 1797598800  # 18/12/2026 13:00 UTC, un passage de milieu de journée


def passage(etat, t, retard):
    env = dict(os.environ, GATE_ETAT=str(etat), GATE_NOW=str(t), GATE_ACTIFS="0", GATE_ROUGES="a",
               GATE_FAILED="0", GATE_RETARD=str(retard))
    sortie = subprocess.run(["bash", str(FILTRE)], env=env, capture_output=True, text=True, check=True).stdout
    return json.loads(sortie.strip().splitlines()[-1])["wakeAgent"]


def test_meme_carte_en_retard_ne_reveille_qu_une_fois(tmp_path):
    etat = tmp_path / "e.json"
    assert passage(etat, DEBUT, 0) is True          # premier passage du jour
    assert passage(etat, DEBUT + 1800, 1) is True   # la carte passe en retard
    assert passage(etat, DEBUT + 3600, 1) is False  # même carte, rien de nouveau
    assert passage(etat, DEBUT + 5400, 2) is True   # une carte de plus en retard
    assert passage(etat, DEBUT + 7200, 2) is False
