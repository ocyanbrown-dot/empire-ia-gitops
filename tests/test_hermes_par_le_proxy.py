"""Ocyan 17/12 21:12 UTC : le proxy LiteLLM est la route obligée de chaque appel Claude. Relevé du 19/12 09:30 UTC
(etat/passage_oblige.txt) : 69 appels de Hermes dans l'heure, 0 par le proxy ; Hermes appelle Claude par le plugin
officiel claude-subscription-directsdk-experimental, qui refuse ANTHROPIC_BASE_URL et n'accepte que son réglage
upstream_url (http:// permis vers une adresse de bouclage) avec l'en-tête du proxy dans ANTHROPIC_CUSTOM_HEADERS du .env
de Hermes (README du plugin, section « Organization gateway »). La tâche réelle est jouée par ansible-playbook : route
posée quand le proxy est prêt, retirée sinon (une adresse posée par quelqu'un d'autre reste). Rouge sur main."""
import os
import shutil
import subprocess

import pytest
import yaml

from conftest import RACINE

TACHES = os.path.join(RACINE, "roles/passage_litellm/tasks/hermes_route.yml")
PLUGIN = "claude-subscription-directsdk-experimental"


def jouer(tmp_path, pret, config, env="", vue=True):
    if not shutil.which("ansible-playbook"):
        pytest.skip("ansible-playbook absent")
    assert os.path.exists(TACHES), "roles/passage_litellm/tasks/hermes_route.yml absent"
    (tmp_path / "config.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    (tmp_path / ".env").write_text(env, encoding="utf-8")
    pb = [{"hosts": "localhost", "gather_facts": False,
           "vars": {"passage_litellm_url": "http://127.0.0.1:4000", "passage_litellm_pret": pret,
                    "passage_litellm_router_hermes": True, "passage_litellm_entete_cle": "Bearer sk-essai",
                    "passage_litellm_hermes_entete_vue": vue,
                    "passage_litellm_hermes_config": str(tmp_path / "config.yaml"),
                    "passage_litellm_hermes_env": str(tmp_path / ".env")},
           "tasks": [{"ansible.builtin.include_tasks": TACHES}]}]
    f = tmp_path / "pb.yml"
    f.write_text(yaml.safe_dump(pb), encoding="utf-8")
    r = subprocess.run(["ansible-playbook", "-i", "localhost,", "-c", "local", str(f)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-800:]
    return yaml.safe_load((tmp_path / "config.yaml").read_text()), (tmp_path / ".env").read_text()


def reglages(c):
    return c["plugins"]["entries"][PLUGIN]["settings"]


def test_route_posee_quand_le_proxy_est_pret(tmp_path):
    base = {"model": {"provider": PLUGIN}, "plugins": {"entries": {PLUGIN: {"settings": {"extra_usage": "stop"}}}}}
    c, env = jouer(tmp_path, True, base, "AUTRE=1\n")
    assert reglages(c) == {"extra_usage": "stop", "upstream_url": "http://127.0.0.1:4000"}
    assert "AUTRE=1" in env and "ANTHROPIC_CUSTOM_HEADERS=x-litellm-api-key: Bearer sk-essai" in env


def test_route_retiree_quand_le_proxy_ne_l_est_pas(tmp_path):
    base = {"plugins": {"entries": {PLUGIN: {"settings": {"extra_usage": "stop", "upstream_url": "http://127.0.0.1:4000"}}}}}
    c, env = jouer(tmp_path, False, base, "ANTHROPIC_CUSTOM_HEADERS=x-litellm-api-key: Bearer sk-essai\nAUTRE=1\n")
    assert reglages(c) == {"extra_usage": "stop"} and "ANTHROPIC_CUSTOM_HEADERS" not in env and "AUTRE=1" in env


def test_adresse_d_un_autre_jamais_retiree(tmp_path):
    base = {"plugins": {"entries": {PLUGIN: {"settings": {"upstream_url": "https://passerelle.exemple"}}}}}
    c, _ = jouer(tmp_path, False, base)
    assert reglages(c)["upstream_url"] == "https://passerelle.exemple"


def test_adresse_attend_que_la_passerelle_porte_l_en_tete(tmp_path):
    """La passerelle lit son .env au démarrage : tant qu'elle ne porte pas l'en-tête, seule la ligne du .env est posée."""
    base = {"plugins": {"entries": {PLUGIN: {"settings": {"extra_usage": "stop"}}}}}
    c, env = jouer(tmp_path, True, base, "", vue=False)
    assert reglages(c) == {"extra_usage": "stop"}
    assert "ANTHROPIC_CUSTOM_HEADERS=x-litellm-api-key: Bearer sk-essai" in env
