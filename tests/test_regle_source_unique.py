"""[F-26] / [R-22] (Ocyan 19/12 03:06Z « plus de contradiction svp ») : eau.txt disait le portable à 7.1 % (lu
directement dans windows_exporter) pendant que la charte, lue dans Prometheus, n'avait aucune mesure de lui. Une seule
source par mesure : machine:cpu_travail:pourcent dans Prometheus. Rouge sur main : eau_mesure.py lisait les
exportateurs, Sloth recalculait le CPU, et ni la règle ni l'alerte MachineSansMesure n'existaient."""
import os
import shutil

from conftest import RACINE


def test_source_unique(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["source_unique"](RACINE) == []
    copie = tmp_path / "depot"
    for d in ("docs", "ci", "roles", "slo"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    p = copie / "slo/eau.yaml"
    p.write_text(p.read_text(encoding="utf-8").replace(
        'max(machine:cpu_travail:pourcent{machine="vps"}) > bool 30',
        '(1 - avg(rate(node_cpu_seconds_total{machine="vps",mode="idle"}[2m]))) * 100 > bool 30'), encoding="utf-8")
    assert any("eau-vps-sous-30" in f for f in regles.TESTS["source_unique"](str(copie)))


def test_eau_mesure_lit_prometheus(charger):
    """La mesure de l'eau vient de Prometheus ; une machine sans série est dite illisible avec cette cause."""
    eau = charger("roles/eau/files/eau_mesure.py")
    import json

    def lire(url):
        return json.dumps({"status": "success", "data": {"result": []}})

    m = eau.mesurer_prometheus("http://prom", ["portable"], lire)
    assert "aucune mesure dans Prometheus" in m["portable"]["erreur"]
