"""HolmesGPT (#388) : la CLI v0.50.0 a renomme l'option --config-file en --config.
Rouge sur main (le role passait --config-file -> rc=2, diagnostic vide, aucune serie
empire_holmes_canari_*). Vert sur la tete. Panne connue docs/erreurs_connues/holmes_garde.md.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SVC = ROOT / "roles/holmes_garde/templates/holmes-garde@.service.j2"
TSK = ROOT / "roles/holmes_garde/tasks/main.yml"


def test_service_utilise_config_pas_config_file():
    t = SVC.read_text(encoding="utf-8")
    assert "--config-file" not in t, (
        "HolmesGPT v0.50.0 rejette --config-file (No such option). Utiliser --config."
    )
    assert "investigate alertmanager --config " in t


def test_tasks_utilise_config_pas_config_file():
    t = TSK.read_text(encoding="utf-8")
    assert "--config-file" not in t, "idem tasks/main.yml : --config, pas --config-file"
    assert "--config" in t
