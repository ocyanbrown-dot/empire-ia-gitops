"""Job node : une collecte de 10 s sur la tour ne doit pas passer pour une panne (issue 717).

Le 22/12, la tour répondait en 6 à 10 s pour un délai par défaut de 10 s : 11 % des collectes échouaient en 1 h, et
chaque trou rallumait les mêmes alertes GitOps comme nouvelles.
"""
import pathlib
import re

CONF = pathlib.Path(__file__).resolve().parents[1] / "roles/verite/templates/prometheus.yml.j2"


def test_delai_du_job_node_entre_10s_et_l_intervalle():
    texte = CONF.read_text(encoding="utf-8")
    intervalle = int(re.search(r"^  scrape_interval: (\d+)s$", texte, re.M).group(1))
    bloc = re.search(r"^  - job_name: node\n(.*?)(?=^  - job_name:)", texte, re.M | re.S).group(1)
    delai = re.search(r"^    scrape_timeout: (\d+)s$", bloc, re.M)
    assert delai, "job node sans scrape_timeout : délai par défaut de 10 s, trop court pour la tour"
    assert 10 < int(delai.group(1)) <= intervalle
