"""Backstage (module 110) jusqu'à PROBATION EN SERVICE (charte v2, docs/CHARTE_STATUTS.md).

Rouge sur main (19/12 23:20Z) : le job backstage tournait sur l'image officielle 1.55.2, qui plantait au démarrage
(panne connue 20 : « Invalid type in config for key 'backend.listen' »), et la fiche 110 n'avait ni sonde ni objectif
de Sloth ni canari nommés (« sonde à poser », « a_poser ») : Prometheus la calculait DÉCIDÉ (1).
Vert ici : image construite (Tech Insights, plugin Prometheus) figée par son empreinte, quatre sondes Gatus lues de
l'extérieur (prêt, catalogue, canari, témoin), objectif de Sloth backstage-catalogue, preuve complète dans la fiche.
"""
import json
import os
import urllib.parse

import jinja2
import yaml

from conftest import RACINE


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def fiche_110():
    return [m for m in json.loads(lire("docs/SLO_MODULES.json"))["modules"] if m["numero"] == 110][0]


def sondes_gatus():
    defauts = yaml.safe_load(lire("roles/verite/defaults/main.yml"))
    defauts["verite_fiches"] = json.loads(lire("docs/SLO_MODULES.json"))["modules"]
    env = jinja2.Environment(undefined=jinja2.DebugUndefined)
    rendu = yaml.safe_load(env.from_string(lire("roles/verite/templates/57-verite.yaml.j2")).render(**defauts))
    return {e["name"]: e for e in rendu["endpoints"]}, defauts


def test_quatre_sondes_externes_de_backstage():
    sondes, defauts = sondes_gatus()
    base = defauts["verite_backstage_url"]
    assert base == "http://100.64.0.2:7007"
    assert sondes["backstage-pret"]["url"] == base + "/.backstage/health/v1/readiness"
    cat = sondes["backstage-catalogue"]
    q = urllib.parse.parse_qs(urllib.parse.urlparse(cat["url"]).query)
    assert q["filter"] == ["kind=component,spec.type=module"] and q["limit"] == ["1"]
    # Une entité par numéro (module-<numéro>) : deux fiches au même numéro (367 le 20/12) font une seule entité.
    nombre = len({m["numero"] for m in defauts["verite_fiches"]})
    assert "[BODY].totalItems == %d" % nombre in cat["conditions"] and nombre > 500
    for nom, entite, attendu in (("backstage-canari", "fiche-canari", "false"), ("backstage-temoin", "module-110", "true")):
        s = sondes[nom]
        assert s["method"] == "POST" and s["url"].endswith("/api/tech-insights/checks/run/default/component/" + entite)
        assert json.loads(s["body"]) == {"checks": ["entite_description"]}
        assert '[BODY] == pat(*"result":%s*)' % attendu in s["conditions"]


def test_canari_au_catalogue_sans_description_et_api_lisible_sans_jeton():
    job = lire("nomad/jobs/backstage.nomad.hcl")
    canari = job[job.index("  name: fiche-canari"):]
    canari = canari[:canari.index("---")]
    assert "description" not in canari and "type: canari" in canari
    assert "dangerouslyDisableDefaultAuthPolicy: true" in job
    # Le contrôle lu par le canari existe dans l'application construite.
    app = yaml.safe_load(lire("backstage/app/app-config.yaml"))
    assert "entite_description" in app["techInsights"]["factChecker"]["checks"]


def test_job_sur_l_image_construite_empreinte_lue_avant_le_plan():
    job = lire("nomad/jobs/backstage.nomad.hcl")
    assert 'variable "image_empreinte"' in job and 'variable "app_commit"' in job
    assert "image        = local.backstage_image" in job
    plays = yaml.safe_load(lire("site.yml"))
    taches = [t for p in plays for t in p.get("tasks", []) if "Jobs Nomad" in p.get("name", "")]
    noms = [t.get("name", "") for t in taches]
    lecture = noms.index("Empreinte de l'image de Backstage construite (registre local de la tour)")
    plan = next(i for i, n in enumerate(noms) if n.startswith("Plan"))
    assert lecture < plan
    for i in (plan, next(i for i, n in enumerate(noms) if n.startswith("Job soumis"))):
        assert "docker_content_digest" in taches[i]["environment"]["NOMAD_VAR_image_empreinte"]


def test_objectif_de_sloth_du_catalogue():
    slo = yaml.safe_load(lire("slo/backstage.yaml"))
    assert slo["service"] == "backstage"
    s = slo["slos"][0]
    assert s["name"] == "backstage-catalogue" and s["objective"] == 99.0
    assert 'gatus_results_endpoint_success{name="backstage-catalogue"}' in s["sli"]["events"]["error_query"]
    assert "backstage" in yaml.safe_load(lire("roles/verite/defaults/main.yml"))["verite_slo"]


def test_fiche_110_complete_et_preuve_nommee():
    f = fiche_110()
    texte = json.dumps(f, ensure_ascii=False)
    assert "a_poser" not in texte and "sonde à poser" not in texte and "à définir" not in texte
    assert f["sonde_slo"] == "slo-backstage" and f["sonde_sante"] == "backstage-pret"
    assert f["sonde_canari"] == "backstage-canari backstage-temoin"
    p = f["preuve"]
    assert p["installe"] == {"nomad": "backstage"} and p["demarre"] == {"nomad": "backstage"}
    assert 'name="backstage-pret"' in p["repond"]["promql"]
    assert p["travail"] == {"sloth": [["backstage", "backstage-catalogue"]]}
    assert p["canari"]["copies"] == 2
    for nom in ("backstage-canari", "backstage-temoin"):
        assert 'name="%s"' % nom in p["canari"]["promql"]
    assert "=~" not in json.dumps(p)


def test_construction_de_l_image_avec_le_home_de_godadmin():
    """Panne connue 31 : sous raw_exec, HOME=/root ; « docker buildx build --file » sort en 125 (greffon introuvable)."""
    job = lire("nomad/jobs/backstage-image.nomad.hcl")
    tache = job[job.index('task "image"'):]
    assert 'user = "godadmin"' in tache
    assert 'HOME          = "/home/godadmin"' in tache and 'DOCKER_CONFIG = "/home/godadmin/.docker"' in tache
