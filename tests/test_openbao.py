"""Route naturelle, pièce 2 : OpenBao (issue #643 ; Ocyan 20/12 00:42Z « il faut pas que ça rentre dans des murs »).

OpenBao tourne en job Nomad sans aucune étape à la main (scellement statique, auto-initialisation HCL), chaque job s'y
connecte avec son identité de charge Nomad (méthode jwt-nomad), l'OpenBao Agent du canari rend le secret canari, et
l'intégration native de Nomad (bloc vault) est essayée. Rouge sur main : aucun job openbao, aucun canari, fiche 277 sans
preuve, aucun bloc vault dans la config de Nomad. Pannes connues : docs/erreurs_connues/openbao.md."""
import json
import os
import re

import yaml

from conftest import RACINE


def _lire(chemin):
    return open(os.path.join(RACINE, chemin), encoding="utf-8").read()


def _config_openbao():
    job = _lire("nomad/jobs/openbao.nomad.hcl")
    m = re.search(r'destination = "local/openbao.hcl".*?<<-EOT\n(.*?)\n\s*EOT', job, re.S)
    assert m, "gabarit local/openbao.hcl absent"
    return job, m.group(1)


def test_scellement_statique_et_auto_initialisation_hcl():
    job, conf = _config_openbao()
    assert 'openbao/openbao:${local.openbao_image}' in job and '"2.7.4@sha256:' in job
    # Clé lue dans la seule variable Nomad du job, jamais écrite dans le dépôt (ligne 12 : env://, pas de fichier).
    assert '{{ with nomadVar "nomad/jobs/openbao" }}BAO_CLE_SCELLEMENT={{ .cle_scellement }}{{ end }}' in job
    assert 'seal "static"' in conf and 'current_key    = "env://BAO_CLE_SCELLEMENT"' in conf
    # Forme HCL seulement (openbao#4202), aucun disable_mlock (ligne 6).
    assert 'initialize "moteurs"' in conf and '"initialize"' not in conf
    assert "disable_mlock" not in conf


def test_jwks_sans_validation_et_sans_emetteur_impose():
    _, conf = _config_openbao()
    # Ligne 9 : une config JWT qui échoue au premier démarrage bloque le stockage pour toujours (GH-2908).
    assert "skip_jwks_validation = true" in conf
    assert 'jwks_url             = "http://100.64.0.2:4646/.well-known/jwks.json"' in conf
    # Ligne 11 : pas de bound_issuer, un jeton signé avant oidc_issuer n'a pas de claim iss (mur).
    assert not re.search(r"^\s*bound_issuer\s*=", conf, re.M)
    assert 'bound_audiences         = ["openbao"]' in conf and 'default_role         = "nomad-taches"' in conf


def test_audit_declaratif():
    _, conf = _config_openbao()
    # Ligne 10 : la création d'audit par l'API est refusée par défaut.
    assert 'audit "file" "sortie"' in conf and "sys/audit/" not in conf


def test_reseau_hote_et_volume_de_la_tour():
    job = _lire("nomad/jobs/openbao.nomad.hcl")
    assert 'network_mode   = "host"' in job and 'source          = "openbao-donnees"' in job
    vol = _lire("nomad/volumes/openbao-donnees.volume.hcl")
    assert "uid  = 100" in vol and "gid  = 1000" in vol


def test_cle_de_scellement_tiree_une_fois_dans_nomad():
    plays = yaml.safe_load(_lire("site.yml"))
    play = [p for p in plays if p.get("name", "").startswith("Jobs Nomad")][0]
    taches = {t.get("name", ""): t for t in play["tasks"]}
    fichier = taches["Clé de scellement d'OpenBao (fichier 0600 du contrôleur, tirée une fois)"]["ansible.builtin.copy"]
    assert fichier["force"] is False and "length=64" in fichier["content"]
    var = taches["Clé de scellement d'OpenBao rangée dans les variables de Nomad (seulement si elle n'y est pas)"]
    assert var["ansible.builtin.uri"]["url"].endswith("/v1/var/nomad/jobs/openbao?cas=0") and var["no_log"] is True
    assert "Volume du stockage d'OpenBao créé (seulement s'il est absent)" in taches


def test_canari_agent_avec_identite_de_charge():
    job = _lire("nomad/jobs/canari-openbao.nomad.hcl")
    assert 'name = "openbao"' in job and 'aud  = ["openbao"]' in job
    assert "bao agent -config=/local/agent.hcl" in job and "exit_after_auth = true" in job
    assert 'path                     = "/secrets/nomad_openbao.jwt"' in job
    assert 'nomadService "openbao"' in job and 'secret \\"secret/data/canari\\"' in job


def test_bloc_vault_natif_de_nomad():
    gabarit = _lire("roles/nomad/templates/nomad.hcl.j2")
    assert 'jwt_auth_backend_path = "jwt-nomad"' in gabarit and 'aud = ["openbao"]' in gabarit
    assert "vault {}" in _lire("nomad/jobs/canari-openbao-nomad.nomad.hcl")


def test_fiche_277_preuve_et_objectif_sloth():
    fiches = {m["numero"]: m for m in json.loads(_lire("docs/SLO_MODULES.json"))["modules"]}
    f = fiches[277]
    assert f["preuve"]["travail"]["sloth"] == [["openbao", "openbao-secret-rendu"]]
    assert 'parent_id="canari-openbao"' in f["preuve"]["canari"]["promql"]
    assert f["preuve"]["installe"] == {"nomad": "openbao"}
    slo = yaml.safe_load(_lire("slo/openbao.yaml"))
    assert slo["slos"][0]["name"] == "openbao-secret-rendu"
    assert "openbao" in yaml.safe_load(_lire("roles/verite/defaults/main.yml"))["verite_slo"]
    assert "job_name: openbao" in _lire("roles/verite/templates/prometheus.yml.j2")
