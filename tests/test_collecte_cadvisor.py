"""19/12 15:41Z : Prometheus ne lit pas cAdvisor sur le VPS (« context deadline exceeded », aussi à 12:28Z), l'objectif
cadvisor-mesure-des-services brûle depuis 12:09Z et cAdvisor (583) reste INSTALLÉ. Skill diagnosing-bugs : lire la
cause avant tout correctif. Rouge sur main : garde_derive.txt ne dit ni la durée de la collecte face au délai permis, ni
la part de collectes réussies, ni le nombre de séries, ni le CPU que prend cAdvisor face à sa part Nomad (et le temps
où le noyau le freine), ni la part du CPU du VPS prise par l'hébergeur (steal)."""
import os

import jinja2
import yaml

from conftest import RACINE

CLES = ("cadvisor_duree", "cadvisor_delai", "cadvisor_reussies", "cadvisor_series", "cadvisor_cpu", "cadvisor_part",
        "cadvisor_freine", "cpu_vole")


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def test_garde_derive_dit_pourquoi_la_collecte_de_cadvisor_echoue():
    d = yaml.safe_load(lire("roles/verite/defaults/main.yml"))["verite_niveaux_requetes"]
    assert set(CLES) <= set(d)
    assert 'job="cadvisor"' in d["cadvisor_duree"] and "scrape_timeout_seconds" in d["cadvisor_delai"]
    assert 'exported_job="cadvisor"' in d["cadvisor_cpu"] and "throttled" in d["cadvisor_freine"]
    gabarit = lire("roles/verite/templates/garde_derive.txt.j2")
    bloc = gabarit[gabarit.index("Niveaux des modules (charte v2"):]
    bloc = bloc[:bloc.index("{% endif %}\n", bloc.index("sort(attribute='metric.numero')")) + len("{% endif %}\n")]

    def res(cle, items):
        return {"item": {"key": cle}, "status": 200, "json": {"data": {"result": items}}}
    m = {"machine": "vps"}
    h = {"host": "vps"}
    lus = {"results": [
        res("niveaux", []),
        res("cadvisor_duree", [{"metric": m, "value": [1797000000, "10.0"]}]),
        res("cadvisor_delai", [{"metric": m, "value": [1797000000, "10"]}]),
        res("cadvisor_reussies", [{"metric": m, "value": [1797000000, "0.4"]}]),
        res("cadvisor_series", [{"metric": m, "value": [1797000000, "51234"]}]),
        res("cadvisor_cpu", [{"metric": h, "value": [1797000000, "98.5"]}]),
        res("cadvisor_part", [{"metric": h, "value": [1797000000, "100"]}]),
        res("cadvisor_freine", [{"metric": h, "value": [1797000000, "2500000000"]}]),
        res("cpu_vole", [{"metric": m, "value": [1797000000, "0.42"]}]),
    ] + [res(c, []) for c in ("illisibles", "compte", "non_nommees", "cout", "gatus", "gatus_jauge", "preuves_fausses",
                                   "budgets", "envois_rates", "envois_rates_1h", "reserve_github", "appels_github")]}
    env = jinja2.Environment(trim_blocks=True)
    env.filters["strftime"] = lambda f, t, utc=True: "2026-12-19 16:30:00"
    texte = env.from_string(bloc).render(verite_niveaux_lus=lus, verite_url_depuis_vps="http://p")
    assert "collecte de cAdvisor, machine vps : 10.0 s au plus en 1 h (délai permis 10 s), 40 % réussies, 51234 séries" in texte
    assert "CPU de cAdvisor, machine vps : 98.5 MHz en moyenne sur 1 h pour une part de 100 MHz, freiné 2.50 s" in texte
    assert "CPU du vps pris par l'hébergeur (steal) en 1 h : 42.0 %" in texte
