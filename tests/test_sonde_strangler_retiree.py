"""Oui d'Ocyan du 19/12 16:01Z (« je dis oui aux deux ») : la tâche strangler-executeur de Hermes est retirée (PR 551,
~/.hermes/cron/jobs.json relu à 11:26 ET sans elle). Son battement Gatus battements/strangler-executeur, rouge depuis
14:37Z, ne peut plus jamais être poussé : il compterait comme une panne. Rouge sur main."""
import yaml

from conftest import RACINE


def test_battement_de_la_tache_retiree_est_retire():
    d = yaml.safe_load(open(RACINE + "/roles/gatus_preuves/defaults/main.yml", encoding="utf-8"))
    assert "strangler-executeur" in d["gatus_sondes_retirees"]
