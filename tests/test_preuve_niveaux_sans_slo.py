"""Les preuves « démarré » et « répond » ne lisent pas une sonde slo-* (issue #863).

Une sonde slo-* juge le résultat du travail. Lue au niveau 3 ou 4, une simple pointe de CPU faisait tomber le module 47
au niveau 2 alors que son worker tournait. Le travail se juge dans la preuve de travail (Sloth).
"""
import json
import pathlib
import re

RACINE = pathlib.Path(__file__).resolve().parent.parent
# Fiches d'avant la règle : cette liste ne peut que descendre.
A_CORRIGER = {26, 334}


def test_demarre_et_repond_ne_lisent_pas_un_slo():
    fiches = json.loads((RACINE / "docs/SLO_MODULES.json").read_text(encoding="utf-8"))["modules"]
    fautives = {
        m["numero"]
        for m in fiches
        for niveau in ("demarre", "repond")
        if re.search(r'name=~?"[^"]*slo-', ((m.get("preuve") or {}).get(niveau) or {}).get("promql", ""))
    }
    assert fautives == A_CORRIGER
