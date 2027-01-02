"""Route naturelle, pièce 1 (issue #635 ; Ocyan 20/12 00:42Z « Il faut juste que ça se fasse naturellement. Comme de
l'eau qui s'en va retrouver une rivière… il faut pas que ça rentre dans des murs »).

Chaque tâche de chaque job Nomad du dépôt reçoit d'office son jeton signé par Nomad (identité de charge « passerelle »)
et les variables standard des SDK officiels (OPENAI_BASE_URL, ANTHROPIC_BASE_URL, OPENAI_API_KEY, ANTHROPIC_AUTH_TOKEN),
lues dans la variable Nomad partagée nomad/jobs. Rouge sur main : aucune tâche n'a ce bloc, les serveurs Nomad n'ont pas
d'émetteur (jeton sans iss, refusé par jwtAuth d'agentgateway), aucune fiche ni canari."""
import glob
import json
import os
import re

import yaml

from conftest import RACINE

JOBS = sorted(glob.glob(os.path.join(RACINE, "nomad/jobs/*.nomad.hcl")))


# La porte elle-même : LiteLLM lit ANTHROPIC_BASE_URL et ANTHROPIC_AUTH_TOKEN dans son environnement (common_utils.py,
# v1.114.0). Avec ce bloc, chaque appel Claude repartirait vers la passerelle avec le jeton de Nomad au lieu d'aller à
# Anthropic avec l'abonnement de l'appelant (docs/erreurs_connues/passage_litellm.md, ligne 18).
PORTES = {"porte-litellm.nomad.hcl:porte-litellm"}


def _taches(texte):
    """Corps de chaque bloc task "x" { ... } (accolades comptées, chaînes et heredocs ignorés grossièrement)."""
    corps = []
    for m in re.finditer(r'^(\s*)task "([^"]+)" \{\s*$', texte, re.M):
        debut, niveau, i = m.end(), 1, m.end()
        while niveau and i < len(texte):
            niveau += {"{": 1, "}": -1}.get(texte[i], 0)
            i += 1
        corps.append((m.group(2), texte[debut:i]))
    return corps


def test_chaque_tache_recoit_jeton_et_variables():
    manque = []
    for chemin in JOBS:
        for nom, corps in _taches(open(chemin, encoding="utf-8").read()):
            ok = ('name        = "passerelle"' in corps and 'aud         = ["empire-passerelle"]' in corps
                  and "env         = true" in corps and "file        = true" in corps
                  and 'OPENAI_API_KEY={{ env "NOMAD_TOKEN_passerelle" }}' in corps
                  and 'ANTHROPIC_AUTH_TOKEN={{ env "NOMAD_TOKEN_passerelle" }}' in corps
                  and "OPENAI_BASE_URL={{ .openai_base_url }}" in corps
                  and "ANTHROPIC_BASE_URL={{ .anthropic_base_url }}" in corps
                  # Jamais de gabarit bloqué (hashicorp/nomad #28867) : la variable absente ne retient aucun job.
                  and 'nomadVarExists "nomad/jobs"' in corps)
            if f"{os.path.basename(chemin)}:{nom}" in PORTES:
                assert "ANTHROPIC_BASE_URL=" not in corps and "ANTHROPIC_AUTH_TOKEN=" not in corps, "la porte tournerait en rond"
                continue
            if not ok:
                manque.append(f"{os.path.basename(chemin)}:{nom}")
    assert JOBS and not manque, manque


def test_serveurs_nomad_signent_avec_un_emetteur():
    gabarit = open(os.path.join(RACINE, "roles/nomad/templates/nomad.hcl.j2"), encoding="utf-8").read()
    serveur = gabarit.split("server {", 1)[1].split("\nclient {", 1)[0]
    assert 'oidc_issuer      = "http://{{ nomad_serveur_adresse | default(\'100.64.0.2\') }}:4646"' in serveur


def test_variable_partagee_posee_par_le_play_jobs_nomad():
    plays = yaml.safe_load(open(os.path.join(RACINE, "site.yml"), encoding="utf-8"))
    play = [p for p in plays if p.get("name", "").startswith("Jobs Nomad")][0]
    assert play["vars"]["passerelle_openai_base_url"] == "{{ passerelle_adresse }}/v1"
    assert play["vars"]["passerelle_adresse"] == "http://100.64.0.1:5798"
    taches = [t for t in play["tasks"] if "nomad/jobs" in t.get("name", "") and "passerelle" in t.get("name", "")]
    assert taches and "nomad var put" in taches[0]["ansible.builtin.shell"]
    noms = [t.get("name", "") for t in play["tasks"]]
    assert noms.index(taches[0]["name"]) < [i for i, n in enumerate(noms) if n.startswith("Plan")][0]


def test_canari_verifie_signature_emetteur_audience():
    job = open(os.path.join(RACINE, "nomad/jobs/canari-route.nomad.hcl"), encoding="utf-8").read()
    assert "smallstep/step-cli:0.31.1@sha256:" in job
    assert "step crypto jwt verify --jwks /tmp/jwks.json --iss http://100.64.0.2:4646 --aud empire-passerelle" in job
    assert "--subtle" not in job
    assert 'network_mode   = "host"' in job
    # Nomad interpole ${...} dans les arguments du pilote : une forme ${VAR:-} y fait échouer la tâche (essai 20/12).
    # Cablage durci #588 : la recuperation de la JWKS tolere un blip reseau transitoire du noeud (retry borne,
    # delai par essai) sans jamais baisser l'exigence signature/emetteur/audience ; un echec persistant reste un echec.
    assert "while [ $i -le 5 ]" in job
    assert "wget -q -T 8 -O /tmp/jwks.json http://100.64.0.2:4646/.well-known/jwks.json" in job
    assert "[ -s /tmp/jwks.json ] || exit 1" in job
    assert "trap " in job and "etape=jwks-injoignable" in job
    assert "${OPENAI" not in job and "$${" not in job


def test_fiche_588_preuve_et_objectif_sloth():
    fiches = {m["numero"]: m for m in json.load(open(os.path.join(RACINE, "docs/SLO_MODULES.json"), encoding="utf-8"))["modules"]}
    f = fiches[588]
    assert f["preuve"]["travail"]["sloth"] == [["route-naturelle", "route-naturelle-jeton-et-variables"]]
    assert 'parent_id="canari-route"' in f["preuve"]["canari"]["promql"]
    slo = yaml.safe_load(open(os.path.join(RACINE, "slo/route-naturelle.yaml"), encoding="utf-8"))
    assert slo["service"] == "route-naturelle" and slo["slos"][0]["name"] == "route-naturelle-jeton-et-variables"
    defauts = yaml.safe_load(open(os.path.join(RACINE, "roles/verite/defaults/main.yml"), encoding="utf-8"))
    assert "route-naturelle" in defauts["verite_slo"]
