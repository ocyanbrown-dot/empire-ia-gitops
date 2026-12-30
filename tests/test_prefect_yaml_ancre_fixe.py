"""30/12 02:05Z, module 104 descendu de 5 à 4.5 sans panne : aucun flux appels-repetes fini pendant 78 min.

« interval » sans « anchor_date » dans un prefect.yaml : Prefect ancre l'horaire à l'heure du déploiement, donc chaque
« prefect deploy --all » repousse le passage suivant d'un intervalle complet. Même défaut que les canaris le 29/12
(test_canari_prefect_ancre_fixe.py), ici pour tous les prefect.yaml du dépôt.
"""
import glob
import os
from datetime import datetime, timedelta, timezone

import jinja2
import pytest
import yaml

from conftest import RACINE

GABARITS = sorted(glob.glob(os.path.join(RACINE, "roles/*/templates/prefect.yaml*")))
VALEURS = {"production_flux_dossier": "/flux", "prefect_pool": "eau", "prefect_file_commune": "commun",
           "production_flux_heure": "0 6 * * *"}


def intervalles(chemin, machine):
    env = jinja2.Environment(trim_blocks=True)
    env.filters["to_json"] = lambda v: '"%s"' % v
    texte = env.from_string(open(chemin, encoding="utf-8").read()).render(prefect_file=machine, **VALEURS)
    return [(d["name"], h) for d in yaml.safe_load(texte)["deployments"]
            for h in d.get("schedules") or [] if "interval" in h]


def test_le_prefect_yaml_de_la_chaine_est_lu():
    assert GABARITS
    assert "appels-repetes" in [n for g in GABARITS for n, _ in intervalles(g, "vps")]


@pytest.mark.parametrize("machine", ["vps", "tour", "portable"])
def test_chaque_intervalle_a_une_ancre_fixe(machine):
    for g in GABARITS:
        for nom, h in intervalles(g, machine):
            assert h.get("anchor_date"), nom + " : interval sans anchor_date, chaque redéploiement repousse le passage"
            ancre = datetime.fromisoformat(str(h["anchor_date"]))
            assert ancre.tzinfo is not None, nom + " : ancre sans fuseau"
            assert ancre < datetime.now(timezone.utc) - timedelta(days=1), nom
