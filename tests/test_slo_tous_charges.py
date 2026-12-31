"""31/12 04:38Z, sonde slo-sloth-specs rouge : slo/montage-mpt.yaml ajouté (#977) sans son nom dans verite_slo, donc jamais
chargé dans Prometheus. Chaque fichier slo/*.yaml doit être dans la liste, et la liste ne nomme aucun fichier absent.
"""
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]


def test_chaque_objectif_du_depot_est_charge_dans_prometheus():
    defauts = yaml.safe_load((RACINE / "roles/verite/defaults/main.yml").read_text(encoding="utf-8"))
    assert sorted(defauts["verite_slo"]) == sorted(f.stem for f in (RACINE / "slo").glob("*.yaml"))
