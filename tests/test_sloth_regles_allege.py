"""L'objectif sloth-regles lit les échecs directement. Issue #836 : total - (total - échecs) calculait deux fois de trop
le total sur chaque fenêtre, dans un des cinq groupes de règles les plus lents de Prometheus.
Rouge sur main : le total est dans error_query."""
import os

import yaml

from conftest import RACINE


def test_erreur_sans_recalcul_du_total():
    with open(os.path.join(RACINE, "slo", "sloth.yaml"), encoding="utf-8") as f:
        evenements = yaml.safe_load(f)["slos"][0]["sli"]["events"]
    assert "prometheus_rule_evaluation_failures_total" in evenements["error_query"]
    assert "prometheus_rule_evaluations_total" not in evenements["error_query"]
    assert "prometheus_rule_evaluations_total" in evenements["total_query"]
