"""19/12 22:44 ET (vrai_compte) : slo-ansible-pull rouge, « erreur 5 min illisible ». Cause lue dans la requête : la
comparaison « < 360 » sans bool filtrait l'échantillon, donc une fenêtre hors synchro rendait une erreur ABSENTE au
lieu de 100 %. Rouge sur main : la requête n'a ni bool ni compte de la mesure absente."""
import yaml

from conftest import RACINE


def test_erreur_ansible_pull_toujours_lisible():
    slo = yaml.safe_load(open(RACINE + "/slo/ansible-pull.yaml", encoding="utf-8"))["slos"][0]["sli"]["events"]
    assert ">= bool 360" in slo["error_query"] and "or vector(1)" in slo["error_query"]
    assert "< 360" not in slo["error_query"]
    assert "[{{.window}}:1m]" in slo["error_query"] and "[{{.window}}:1m]" in slo["total_query"]
