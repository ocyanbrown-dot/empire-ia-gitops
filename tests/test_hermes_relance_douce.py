"""Ocyan 19/12 16:01 UTC : « Je dis oui. En autant que rien ne brise. Oui. » (redémarrage de la passerelle de Hermes pour
qu'elle passe par LiteLLM). Relevé du 19/12 16:00 UTC (etat/passage_oblige.txt) : 25 appels de Hermes dans l'heure, 0 par
le proxy, upstream_url jamais posé. Cause : le lot 15 attendait de voir l'en-tête du proxy dans /proc/<pid>/environ de la
passerelle ; or Hermes charge son .env dans os.environ en Python (directsdk_setup.scrub_hermes_internal_env : « Hermes
loads the launch profile's .env into os.environ »), et /proc/<pid>/environ ne montre que l'environnement du lancement :
la condition ne pouvait jamais devenir vraie. Nouvelle preuve : la passerelle qui tourne a démarré après la dernière
écriture du .env. Sinon, une seule relance en douceur par le rechargement officiel de l'unité (ExecReload = SIGUSR1 :
Hermes finit les tours en cours puis systemd le relance), et la route n'est posée qu'une fois la nouvelle passerelle
active. systemctl et ps sont remplacés par des faux sur le PATH ; la tâche réelle est jouée par ansible-playbook."""
import os
import shutil
import subprocess
import time

import pytest
import yaml

from conftest import RACINE

TACHES = os.path.join(RACINE, "roles/passage_litellm/tasks/hermes_route.yml")
PLUGIN = "claude-subscription-directsdk-experimental"

FAUX_SYSTEMCTL = """#!/bin/bash
echo "$*" >> "$FAUX/appels"
case "$*" in
  *"-p MainPID"*) cat "$FAUX/pid" ;;
  *"-p ExecReload"*) cat "$FAUX/execreload" ;;
  *"-p ActiveState"*) cat "$FAUX/etat" ;;
  *reload*) if [ -f "$FAUX/nouveau_pid" ]; then cp "$FAUX/nouveau_pid" "$FAUX/pid"; echo 0 > "$FAUX/age"; fi ;;
esac
"""
FAUX_PS = """#!/bin/bash
cat "$FAUX/age"
"""


def jouer(tmp_path, pret=True, age=100000, nouveau=True, env_ancien=False, execreload="{ path=/bin/kill ; argv[]=/bin/kill -USR1 $MAINPID }"):
    if not shutil.which("ansible-playbook"):
        pytest.skip("ansible-playbook absent")
    faux = tmp_path / "faux"
    bin_ = tmp_path / "bin"
    faux.mkdir()
    bin_.mkdir()
    for nom, texte in (("systemctl", FAUX_SYSTEMCTL), ("ps", FAUX_PS)):
        (bin_ / nom).write_text(texte)
        (bin_ / nom).chmod(0o755)
    (faux / "pid").write_text("4242\n")
    (faux / "age").write_text("%d\n" % age)
    (faux / "etat").write_text("active\n")
    (faux / "execreload").write_text(execreload + "\n")
    if nouveau:
        (faux / "nouveau_pid").write_text("5151\n")
    base = {"plugins": {"entries": {PLUGIN: {"settings": {"extra_usage": "stop"}}}}}
    (tmp_path / "config.yaml").write_text(yaml.safe_dump(base), encoding="utf-8")
    env_f = tmp_path / ".env"
    env_f.write_text("ANTHROPIC_CUSTOM_HEADERS=x-litellm-api-key: Bearer sk-essai\n" if env_ancien else "", encoding="utf-8")
    if env_ancien:
        t = time.time() - 3600
        os.utime(env_f, (t, t))
    pb = [{"hosts": "localhost", "gather_facts": False,
           "vars": {"passage_litellm_url": "http://127.0.0.1:4000", "passage_litellm_pret": pret,
                    "passage_litellm_router_hermes": True, "passage_litellm_entete_cle": "Bearer sk-essai",
                    "passage_litellm_hermes_config": str(tmp_path / "config.yaml"),
                    "passage_litellm_hermes_env": str(env_f),
                    "passage_litellm_hermes_unite": "hermes-gateway.service",
                    "passage_litellm_hermes_bilan": str(tmp_path / "bilan.txt"),
                    "passage_litellm_hermes_relance_essais": 3, "passage_litellm_hermes_relance_delai": 0},
           "tasks": [{"ansible.builtin.include_tasks": TACHES}]}]
    f = tmp_path / "pb.yml"
    f.write_text(yaml.safe_dump(pb), encoding="utf-8")
    e = dict(os.environ, PATH="%s:%s" % (bin_, os.environ["PATH"]), FAUX=str(faux))
    r = subprocess.run(["ansible-playbook", "-i", "localhost,", "-c", "local", str(f)], capture_output=True, text=True, env=e)
    assert r.returncode == 0, r.stdout[-1500:]
    appels = (faux / "appels").read_text() if (faux / "appels").exists() else ""
    reglages = yaml.safe_load((tmp_path / "config.yaml").read_text())["plugins"]["entries"][PLUGIN]["settings"]
    return reglages, appels, r.stdout


def test_passerelle_lancee_avant_l_en_tete_relancee_une_fois_puis_route_posee(tmp_path):
    reglages, appels, _ = jouer(tmp_path, age=100000)
    assert appels.count("reload hermes-gateway.service") == 1
    assert reglages.get("upstream_url") == "http://127.0.0.1:4000"
    bilan = (tmp_path / "bilan.txt").read_text()
    assert "passerelle : relancee" in bilan and "route posée : True" in bilan


def test_passerelle_lancee_apres_le_env_ni_relance_ni_attente(tmp_path):
    reglages, appels, _ = jouer(tmp_path, age=0, env_ancien=True)
    assert "reload" not in appels
    assert reglages.get("upstream_url") == "http://127.0.0.1:4000"


def test_proxy_pas_pret_aucune_relance(tmp_path):
    reglages, appels, _ = jouer(tmp_path, pret=False, age=100000)
    assert "reload" not in appels and "upstream_url" not in reglages


def test_nouvelle_passerelle_pas_encore_la_route_attend_sans_echec(tmp_path):
    """Un tour long retient l'ancienne passerelle : la route attend le passage suivant, jamais posée avant."""
    reglages, appels, _ = jouer(tmp_path, age=100000, nouveau=False)
    assert appels.count("reload hermes-gateway.service") == 1
    assert "upstream_url" not in reglages


def test_unite_sans_rechargement_en_douceur_jamais_tuee(tmp_path):
    reglages, appels, _ = jouer(tmp_path, age=100000, execreload="")
    assert "reload" not in appels and "restart" not in appels and "upstream_url" not in reglages
