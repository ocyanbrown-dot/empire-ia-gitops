"""Objectif prometheus-mcp sans mesure (issue #706, alerte SondeSansMesure) : Prometheus lit la durée des appels d'outils
en histogramme natif, la série prom_mcp_tool_call_duration_seconds_count n'existe pas. Rouge sur main : le SLI la lit."""
import os

import yaml

from conftest import RACINE


def test_total_lu_sur_histogramme_natif():
    with open(os.path.join(RACINE, "slo", "prometheus-mcp.yaml"), encoding="utf-8") as f:
        total = yaml.safe_load(f)["slos"][0]["sli"]["events"]["total_query"]
    assert "prom_mcp_tool_call_duration_seconds_count" not in total
    assert "histogram_count(increase(prom_mcp_tool_call_duration_seconds{" in total
