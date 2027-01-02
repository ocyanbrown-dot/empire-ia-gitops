"""Garde-fou anti-derive du one-shot d'administration OpenBao (directive DRY, Refs #1083).

nomad/brouillons/openbao-administration.nomad.hcl rejoue sur le vault VIVANT, en un lancement, les policies ACL et les
roles jwt-nomad du bloc `initialize` de nomad/jobs/openbao.nomad.hcl (qui ne rejoue qu'au bootstrap). Pour ne PAS
dupliquer ce contenu, le brouillon lit nomad/brouillons/openbao-roles.json, projection mecanique de la source unique.

Ce test refuse toute DERIVE : le JSON doit couvrir EXACTEMENT les requetes sys/policies/acl/* + auth/jwt-nomad/role/*
du bloc initialize (corps compris). Rouge le jour ou un role/policy est ajoute a openbao.nomad.hcl (p.ex. instagram,
postiz, amazon) sans regenerer le JSON (ci/regenere_openbao_roles.py), ou l'inverse. Le parseur de la source est le
module partage ci/regenere_openbao_roles.py (meme code pour generer et pour verifier). Pannes : docs/erreurs_connues/openbao.md.
"""
import json
import os
import re

from conftest import RACINE


def _lire(chemin):
    return open(os.path.join(RACINE, chemin), encoding="utf-8").read()


def test_json_couvre_exactement_policies_et_roles(charger):
    regen = charger("ci/regenere_openbao_roles.py")
    attendu = regen.requetes_en_portee(_lire("nomad/jobs/openbao.nomad.hcl"))
    data = json.loads(_lire("nomad/brouillons/openbao-roles.json"))
    obtenu = {r["path"]: r["body"] for r in data["requetes"]}
    # Couverture exacte : memes paths, memes corps (aucun ajout, aucun oubli, aucune divergence de contenu).
    assert obtenu == attendu, (
        "derive entre nomad/brouillons/openbao-roles.json et le bloc initialize d'openbao.nomad.hcl ; "
        "relancer : python3 ci/regenere_openbao_roles.py")
    # Rien hors portee ne s'est glisse dans le JSON (ni montage de moteur, ni config, ni secret/donnee).
    for p in obtenu:
        assert re.match(r"sys/policies/acl/|auth/jwt-nomad/role/", p), \
            "%s n'est ni une policy ACL ni un role jwt-nomad (hors portee du one-shot)" % p
    # Au moins les consommateurs connus sont couverts (non vide, coffre-web + shopify-mcp presents).
    assert "auth/jwt-nomad/role/coffre-web" in obtenu and "auth/jwt-nomad/role/shopify-mcp" in obtenu


def test_brouillon_consomme_la_source_unique_sans_secret():
    b = _lire("nomad/brouillons/openbao-administration.nomad.hcl")
    # Il lit la source unique et la transforme (pas de requetes recopiees dans le HCL).
    assert 'jsondecode(file("nomad/brouillons/openbao-roles.json"))' in b
    assert "auth/jwt-nomad/role/coffre-web" not in b, "un path en dur dans le brouillon = duplication de la source"
    # Identite de charge admin, aucun jeton racine ni secret dans le job.
    assert 'role                     = "administration"' in b
    assert "export BAO_TOKEN=$(cat /local/token)" in b  # le jeton vient du sink auto_auth, jamais ecrit dans le job
    assert "bao write" in b and ' - >/dev/null' in b  # corps par STDIN (bao write <path> -), jamais en argument CLI
    # Brouillon one-shot sur la tour, jamais relance tout seul.
    assert 'type        = "batch"' in b
    assert "node.unique.name" in b and '"tour"' in b
    assert "attempts = 0" in b
    # Journal demande : APPLIQUE:<path> par requete, ADMINISTRATION_TERMINEE a la fin.
    assert "APPLIQUE:" in b and "ADMINISTRATION_TERMINEE" in b


def test_hors_nomad_job_reste_un_brouillon():
    # Le one-shot ne doit JAMAIS etre dans nomad/jobs/ (sinon ansible-pull le soumet toutes les 30 min).
    assert not os.path.exists(os.path.join(RACINE, "nomad/jobs/openbao-administration.nomad.hcl"))
    assert os.path.exists(os.path.join(RACINE, "nomad/brouillons/openbao-administration.nomad.hcl"))
