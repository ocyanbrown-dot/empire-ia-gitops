"""Ocyan 19/12 04:42Z (appel vocal) : « oui, supprime les deux » (pools Prefect « tour » et « vps », NOT_READY, sans
worker depuis le pool unique « eau »). Rouge sur main : rien ne les supprime. Garde : 0 exécution et 0 worker, lus juste
avant dans l'API de Prefect ; sinon le pool est gardé et la preuve dit pourquoi."""
import yaml

from conftest import RACINE


def test_pools_vides_supprimes_seulement_vides():
    d = yaml.safe_load(open(RACINE + "/roles/prefect_serveur/defaults/main.yml", encoding="utf-8"))
    assert d["prefect_pools_retires"] == ["tour", "vps"]
    taches = yaml.safe_load(open(RACINE + "/roles/prefect_serveur/tasks/main.yml", encoding="utf-8"))
    sup = [t for t in taches if t.get("ansible.builtin.uri", {}).get("method") == "DELETE"]
    assert len(sup) == 1
    conditions = " ".join(sup[0]["when"])
    assert "prefect_pools_executions" in conditions and "== 0" in conditions
    assert "prefect_pools_workers" in conditions and "length == 0" in conditions
    assert any("prefect_pools_retires_preuve" in str(t.get("ansible.builtin.copy", {}).get("dest", "")) for t in taches)
    assert "eau" not in d["prefect_pools_retires"]
