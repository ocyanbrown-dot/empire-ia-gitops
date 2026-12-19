"""Preuves de niveau 5 qui mesurent le vrai travail (Ocyan 19/12 18:04Z, « Répare… je veux du concret MAINTENANT »).

52 cache LiteLLM, 329 cache Prefect, 169 agentgateway : leur preuve « travail » était « a_poser », donc jamais EN SERVICE
(charte, règle 11). Chacun a maintenant un objectif Sloth sur ce qu'il produit et, pour les caches, un canari qui
vérifie qu'un appel déjà vu sort du cache. Rouge sur main : aucun de ces objectifs, canaris ni mesures n'existe."""
import json
import os

import yaml

from conftest import RACINE


def _fiche(n):
    return [m for m in json.load(open(os.path.join(RACINE, "docs/SLO_MODULES.json"), encoding="utf-8"))["modules"]
            if m["numero"] == n][0]


def _slo(fichier):
    return yaml.safe_load(open(os.path.join(RACINE, "slo", fichier), encoding="utf-8"))


def test_preuve_travail_nommee_sur_un_objectif_qui_existe():
    for n, (service, objectif) in {52: ("litellm", "litellm-cache-sert"), 329: ("prefect-cache", "prefect-cache-sert"),
                                   169: ("agentgateway", "agentgateway-appels-glm")}.items():
        p = _fiche(n)["preuve"]
        assert p["travail"] == {"sloth": [[service, objectif]]}, n
        spec = _slo(service + ".yaml")
        assert spec["service"] == service and objectif in [s["name"] for s in spec["slos"]], n


def test_canaris_des_caches_nommes():
    assert "litellm_cache_hits_metric_total" in _fiche(52)["preuve"]["canari"]["promql"]
    assert 'flow_name=\\"canari-cache\\"' in json.dumps(_fiche(329)["preuve"]["canari"]["promql"])


def test_canari_prefect_refuse_un_2e_passage_hors_cache(charger):
    c = charger("roles/prefect_worker/files/canari_prefect.py")
    assert c.verdict_cache("Cached") == "cache"
    try:
        c.verdict_cache("Completed")
        raise AssertionError("un 2e passage hors cache doit faire échouer le canari")
    except RuntimeError:
        pass
    assert c.NOM_CACHE == "canari-cache" and c.INTERVALLE_CACHE_S <= 3600


def test_proxy_mesure_et_canari_simule():
    conf = open(os.path.join(RACINE, "roles/passage_litellm/templates/config.yaml.j2"), encoding="utf-8").read()
    assert 'callbacks: ["prometheus"]' in conf and "require_auth_for_metrics_endpoint: false" in conf
    assert "model_name: canari-cache" in conf and "mock_response:" in conf
    job = open(os.path.join(RACINE, "nomad/jobs/canari-cache-litellm.nomad.hcl"), encoding="utf-8").read()
    assert '"model":"canari-cache"' in job and 'nomadVar "nomad/jobs/canari-cache-litellm"' in job
    prom = open(os.path.join(RACINE, "roles/verite/templates/prometheus.yml.j2"), encoding="utf-8").read()
    assert "job_name: litellm" in prom
