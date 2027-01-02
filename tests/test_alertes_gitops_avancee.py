"""Alertes du 23/12 (issue 730) : AucuneAvanceeDepuis1h avec les alertes GitOps. Le canari MCP (585) ne meurt plus faute
de mémoire parce qu'il ne télécharge plus l'image Node ni npx (1,8 Go par passage, OOM à 256 Mo) : c'est désormais une
sonde raw_exec en Python stdlib, aucune image Docker."""
import os
import re

from conftest import RACINE
from test_alertes_gitops_groupe import sous_routes


def test_aucune_avancee_dans_le_groupe_gitops():
    assert len(sous_routes("AucuneAvanceeDepuis1h")) == 1
    assert sous_routes("DisquePresquePlein") == []


def test_canari_mcp_leger_sans_image_node():
    with open(os.path.join(RACINE, "nomad/jobs/prometheus-mcp-canari.nomad.hcl"), encoding="utf-8") as f:
        job = f.read()
    assert 'driver = "raw_exec"' in job
    for absent in ("npx", "node_image", "modelcontextprotocol/inspector", "memory_max"):
        assert absent not in job, absent
    memoire = re.search(r"^\s*memory\s*=\s*(\d+)", job, re.M)
    assert memoire and int(memoire.group(1)) <= 256  # sonde stdlib : petite part mémoire, plus d'OOM npx
