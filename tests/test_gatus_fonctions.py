"""Fiches 55 (battements Gatus) et 108 (sondes au corps) jusqu'à PROBATION EN SERVICE (Ocyan 20/12 00:30Z).

Le 19/12, 55 restait à RÉPOND et 108 à DÉCIDÉ : aucun objectif Sloth, aucun témoin, la sonde couverture-sondes-corps
n'existait pas (« sonde à poser »). Ces tests échouent sur main (script, job et objectifs absents) et passent ici."""
import importlib.util
import io
import json
import re

import jinja2
import pytest
import yaml

from conftest import RACINE

SCRIPT = RACINE + "/roles/verite/files/gatus_fonctions.py"


def _module():
    spec = importlib.util.spec_from_file_location("gatus_fonctions", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _fiches():
    return {m["numero"]: m for m in json.load(open(RACINE + "/docs/SLO_MODULES.json", encoding="utf-8"))["modules"]}


def test_extraire_garde_les_fiches_decidees_et_leurs_sondes():
    g = _module()
    fiches = {"modules": [
        {"numero": 1, "decision": "décidé", "sonde_slo": "slo-a", "sonde_sante": "",
         "preuve": {"repond": {"promql": 'count(gatus_results_endpoint_success{name="a-sante"} == 1)'}}},
        {"numero": 2, "decision": "proposé", "sonde_slo": "slo-b"},
        {"numero": 3, "decision": "décidé", "retire": "19/12", "sonde_slo": "slo-c"},
    ]}
    assert g.extraire(fiches) == {"1": ["a-sante", "slo-a"]}


def test_couverture_compte_corps_et_battements_seulement():
    g = _module()
    statuts = [
        {"name": "corps", "results": [{"conditionResults": [{"condition": "[STATUS] == 200"},
                                                            {"condition": "[BODY].ok == true"}]}]},
        {"name": "longueur", "results": [{"conditionResults": [{"condition": "len([BODY]) > 2"}]}]},
        {"name": "battement", "results": [{"success": False, "conditionResults": []}]},
        {"name": "statut-seul", "results": [{"conditionResults": [{"condition": "[STATUS] == 200"}]}]},
        {"name": "jamais-lu", "results": []},
    ]
    plan = {"1": ["corps"], "2": ["longueur"], "3": ["battement"], "4": ["statut-seul"], "5": ["jamais-lu"], "6": []}
    assert g.couverture(plan, statuts) == (6, 3, ["4", "5", "6"])


def test_temoin_pousse_une_fois_sur_deux():
    g = _module()
    assert [g.doit_pousser(m) for m in (0, 9, 10, 19, 20, 35, 45, 59)] == [True, True, False, False, True, False, True,
                                                                           False]


def test_metrique_absente_quand_la_lecture_rate():
    g = _module()
    e = g.Etat()
    e.poser(fiches=10, manquantes=3, lecture_ok=False)
    assert "\nempire_sondes_corps_manquantes " not in e.texte()
    e.poser(lecture_ok=True)
    assert "empire_sondes_corps_manquantes 3" in e.texte()


def test_job_nomad_sur_la_tour_avec_sa_variable():
    hcl = open(RACINE + "/nomad/jobs/gatus-fonctions.nomad.hcl", encoding="utf-8").read()
    assert 'value     = "tour"' in hcl and "@sha256:" in hcl and "cpu_hard_limit = true" in hcl
    for item in ("script", "plan_sondes", "GATUS_TOKEN"):
        assert '{{ with nomadVar "nomad/jobs/gatus-fonctions" }}{{ .' + item + " }}" in hcl
    taches = yaml.safe_load(open(RACINE + "/taches/gatus_fonctions.yml", encoding="utf-8"))
    assert any("v1/var/nomad/jobs/gatus-fonctions" in str(t.get("ansible.builtin.uri", {}).get("url", "")) for t in taches)
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    p = [p for p in plays if str(p.get("name", "")).startswith("Jobs Nomad")][0]
    noms = [t.get("name") for t in p["tasks"]]
    assert noms.index("Variable Nomad du job gatus-fonctions (taches/gatus_fonctions.yml)") < noms.index(
        "Plan (0 = rien à changer, 1 = changement à appliquer)")


def test_sondes_gatus_temoins_et_battement():
    gab = open(RACINE + "/roles/verite/templates/57-verite.yaml.j2", encoding="utf-8").read()
    env = jinja2.Environment(trim_blocks=True)
    env.filters["urlencode"] = lambda s: s
    conf = yaml.safe_load(env.from_string(gab).render(
        verite_url_depuis_vps="http://p", verite_backstage_url="http://b", verite_fiches=[], verite_slo=[],
        verite_slo_alertes=[], verite_canaris_gatus=[], verite_sante_gatus=[]))
    eps = {e["name"]: e for e in conf["endpoints"]}
    assert "vector(0)" in eps["temoin-corps-faux"]["url"] and "vector(1)" in eps["temoin-corps-bon"]["url"]
    assert "alerts" not in eps["temoin-corps-faux"]
    assert any("[BODY]" in c for c in eps["couverture-sondes-corps"]["conditions"])
    ext = {e["name"]: e for e in conf["external-endpoints"]}
    assert ext["canari-battement-manque"]["heartbeat"] == {"interval": "10m"}
    assert ext["canari-battement-manque"]["group"] == "verite"  # clé verite_canari-battement-manque du job


def test_fiches_55_et_108_prouvent_la_probation():
    d = yaml.safe_load(open(RACINE + "/roles/verite/defaults/main.yml", encoding="utf-8"))
    canaris = {c["nom"] for c in d["verite_canaris_gatus"]}
    f = _fiches()
    for n, service in ((55, "battements"), (108, "sondes-corps")):
        m = f[n]
        assert not m["sli_requete"].startswith("sonde à poser"), n
        assert m["preuve"]["travail"]["sloth"][0][0] == service, n
        assert "promql" in m["preuve"]["canari"], n
        assert m["sonde_canari"] in canaris, n
        assert service in d["verite_slo"], n
        slo = yaml.safe_load(open(f"{RACINE}/slo/{service}.yaml", encoding="utf-8"))
        assert slo["service"] == service and slo["slos"][0]["name"] == m["preuve"]["travail"]["sloth"][0][1]


def test_regle_4_5_generee_pour_55_et_108():
    gab = open(RACINE + "/roles/verite/templates/regles_niveaux.yml.j2", encoding="utf-8").read()
    regles = jinja2.Environment(trim_blocks=True).from_string(gab).render(
        verite_fiches=json.load(open(RACINE + "/docs/SLO_MODULES.json", encoding="utf-8"))["modules"])
    for n in (55, 108):
        assert re.search(r'labels: \{numero: "%d", niveau: "4\.5"\}' % n, regles), n


def test_poussee_limitee_a_un_job():
    """Une poussée limitée (-e nomad_jobs_seuls=[...]) ne resoumet pas les jobs des autres modules."""
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    p = [p for p in plays if str(p.get("name", "")).startswith("Jobs Nomad")][0]
    t = [t for t in p["tasks"] if t.get("name") == "Plan (0 = rien à changer, 1 = changement à appliquer)"][0]
    assert "nomad_jobs_seuls" in t["loop"]


def test_couverture_ne_demande_que_le_dernier_resultat(monkeypatch, tmp_path):
    """24/12 16:09Z : tué faute de mémoire (limite 128 Mio) ; 1000 résultats demandés par sonde, un seul est lu."""
    g = _module()
    plan = tmp_path / "plan.json"
    plan.write_text("{}", encoding="utf-8")
    urls = []

    def urlopen(url, timeout):
        urls.append(url)
        return io.BytesIO(b"[]")

    def arret(_):
        raise SystemExit

    monkeypatch.setattr(g.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(g.time, "sleep", arret)
    with pytest.raises(SystemExit):
        g.boucle_couverture(g.Etat(), "http://gatus", str(plan))
    assert urls == ["http://gatus/api/v1/endpoints/statuses?page=1&pageSize=1"]
