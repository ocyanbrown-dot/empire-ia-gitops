"""Canari MCP Prometheus : l'image Node est la variante -slim (issue 826).

Le canari passe toutes les 10 min et Nomad efface l'image entre deux passages : avec l'image complète, chaque
téléchargement prenait 1,8 Go du SSD de la tour et faussait la prévision de DisqueVaManquer.
"""
import pathlib
import re

JOB = pathlib.Path(__file__).resolve().parents[1] / "nomad/jobs/prometheus-mcp-canari.nomad.hcl"


def test_image_node_slim_et_figee():
    image = re.search(r'^\s*node_image\s*=\s*"([^"]+)"', JOB.read_text(encoding="utf-8"), re.M).group(1)
    assert re.fullmatch(r"[\d.]+-[a-z]+-slim@sha256:[0-9a-f]{64}", image)
