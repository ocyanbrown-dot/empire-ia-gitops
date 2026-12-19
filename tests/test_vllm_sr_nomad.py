"""Module 306 vLLM Semantic Router, remplaçant du routeur maison vole/routeur_semantique.py (issue #19 ; Ocyan 19/12
07:04Z « occupe-toi du putain de routeur fait maison »). Job Nomad léger, hors du VPS, en ExtProc derrière agentgateway
(une seule porte, décision 3 [F-23]) ; pannes connues de v0.5.0 prises en compte (docs/erreurs_connues).
Rouge sur main : le job n'existe pas."""
import os
import re

import yaml

from conftest import RACINE


def job():
    with open(os.path.join(RACINE, "nomad", "jobs", "vllm-sr.nomad.hcl"), encoding="utf-8") as f:
        return f.read()


def config():
    t = job()
    m = re.search(r"data\s*=\s*<<-EOT\n(.*?)\n\s*EOT", t, re.S)
    assert m, "configuration du routeur absente du job"
    return yaml.safe_load(m.group(1))


def test_image_figee_par_empreinte_et_vue_par_renovate():
    t = job()
    assert re.search(r"# renovate: datasource=docker depName=ghcr\.io/vllm-project/semantic-router/vllm-sr\n"
                     r'\s*vllm_sr_image = "v[0-9.]+@sha256:[0-9a-f]{64}"', t)
    assert 'driver       = "docker"' in t or 'driver = "docker"' in t
    assert re.search(r"(?m)^\s*cpu_hard_limit\s*=\s*true\s*$", t)


def test_jamais_sur_le_vps_et_contrainte_ecrite():
    t = job()
    assert re.search(r'# contrainte : plafond du VPS[^\n]*\n\s*constraint \{\s*attribute = "\$\{node\.class\}"\s*'
                     r'operator\s*=\s*"!="\s*value\s*=\s*"leger"', t)


def test_extproc_seulement_aucune_deuxieme_porte():
    c = config()
    assert c["listeners"] == []
    assert re.search(r"static = 50051", job())
    env = re.search(r"env \{(.*?)\}", job(), re.S).group(1)
    assert "VLLM_SR_GATEWAY" not in env  # sans elle, start-router.sh sert l'ExtProc


def test_seule_l_entree_empire_auto_est_routee():
    c = config()
    assert c["entrypoints"] == [{"model_names": ["empire/auto"], "recipe": "default", "default": True}]


def test_modele_de_decision_leger_jamais_vela3():
    c = config()
    dep = c["global"]["model_catalog"]["deployments"]
    assert dep["decideur"]["artifact"] == "vllm-sr/Decision-2.0-Kai-0.6B"
    assert c["global"]["model_catalog"]["system"]["decision_model"] == {"deployment": "decideur"}
    assert "vela3" not in job().split("Jamais vela3-fast")[1]


def test_aucun_repli_ni_escalade_avant_les_correctifs():
    t = re.search(r"<<-EOT\n(.*?)\n\s*EOT", job(), re.S).group(1)
    assert "fallback" not in t  # panne connue 2 (#8218)
    assert "escalate" not in t  # pannes connues 3 et 4 (#8085, #9136)


def test_refus_vers_glm_flash_jamais_le_gros_modele():
    c = config()
    d = {x["name"]: x for x in c["recipes"][0]["decisions"]}
    assert d["refus-vers-glm"]["modelRefs"] == [{"model": "glm-5-3-flash-uncensored"}]
    assert "glm-5-3-uncensored" not in job()


def test_pannes_connues_ecrites():
    with open(os.path.join(RACINE, "docs", "erreurs_connues", "vllm_semantic_router.md"), encoding="utf-8") as f:
        e = f.read()
    for n in ("#8218", "#8085", "#9136", "model_not_found"):
        assert n in e, n


def test_jamais_sur_le_portable_windows():
    """Le client Nomad Windows du portable (classe portable, pas leger) ne doit pas recevoir l'image Linux."""
    assert re.search(r'# contrainte : matériel : image Linux seulement[^\n]*\n\s*constraint \{\s*'
                     r'attribute = "\$\{attr\.kernel\.name\}"\s*value\s*=\s*"linux"', job())
