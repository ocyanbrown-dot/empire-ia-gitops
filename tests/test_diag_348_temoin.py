"""19/12 19:09Z, etat/diag_prefect_automations.txt : le canari de 348 est faux (aucun « Prefect : temoin-echec Failed »
sur le sujet du témoin en 65 min), mais le diagnostic ne dit pas si le flux témoin a tourné ni dans quel état il a
fini. Sans ça, aucune cause vérifiée ([R-16]). Le diagnostic lit les 6 dernières exécutions du flux temoin-echec dans
l'API officielle de Prefect (POST /api/flow_runs/filter) et écrit leur état et leur heure."""
import yaml

from conftest import RACINE


def taches():
    return yaml.safe_load(open(RACINE + "/roles/verite/tasks/main.yml", encoding="utf-8"))


def test_diagnostic_lit_les_executions_du_temoin():
    t = {x.get("name", ""): x for x in taches()}
    lecture = [x for n, x in t.items() if "exécutions du flux témoin" in n]
    assert lecture, "aucune lecture des exécutions du témoin"
    uri = lecture[0]["ansible.builtin.uri"]
    assert uri["url"].endswith("/flow_runs/filter") and uri["method"] == "POST"
    assert "temoin-echec" in str(uri["body"])
    diag = t["Diagnostic Prefect Automations écrit sur le VPS (sujet et accès ntfy masqués)"]
    assert "verite_temoin_executions" in diag["ansible.builtin.copy"]["content"]
