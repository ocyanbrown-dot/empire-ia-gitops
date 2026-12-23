"""Alertes du 23/12 (issue 730) : AucuneAvanceeDepuis1h avec les alertes GitOps, canari MCP sans mort faute de mémoire."""
import os
import re

from conftest import RACINE
from test_alertes_gitops_groupe import sous_routes


def test_aucune_avancee_dans_le_groupe_gitops():
    assert len(sous_routes("AucuneAvanceeDepuis1h")) == 1
    assert sous_routes("DisquePresquePlein") == []


def test_canari_mcp_peut_depasser_256_mo():
    with open(os.path.join(RACINE, "nomad/jobs/prometheus-mcp-canari.nomad.hcl"), encoding="utf-8") as f:
        maximum = re.search(r"^\s*memory_max\s*=\s*(\d+)", f.read(), re.M)
    assert maximum and int(maximum.group(1)) >= 512
