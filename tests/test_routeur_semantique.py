"""Registre 51, semantic-router (routeur_semantique.py) EN SERVICE : toutes les 15 min, un flux Prefect (pool « eau »,
file « tour ») construit un routeur sémantique (aurelio-labs/semantic-router, IndexedRouter) dont l'encodeur de phrases
est nomic-embed-text servi par la porte d'embeddings (100.64.0.1:4001), classe 5 phrases canari de route connue, écrit
un relevé (etat/routeur_semantique.json+.txt) et pousse la sonde Gatus canari-routeur-semantique VERTE seulement si les
5 sont sur la bonne route (objectif 100 %, fiche 51). AUCUN appel de LLM (tri par le sens, FOCUS point 1).

Ces tests n'ont besoin ni du réseau, ni de Prefect, ni de semantic-router : le classifieur (et, pour la panne, le
constructeur) sont injectés. Ils vérifient : le comptage des bonnes routes et le relevé, le battement Gatus VERT à 5/5
et ROUGE sinon, la panne de construction (porte d'embeddings muette) qui laisse le flux lever, le déploiement Prefect
sur la file tour, et la pose par le rôle prefect_worker (sonde centrale du rôle gatus_preuves, installation de la
bibliothèque avec le worker, adresses du maillage)."""
import json
import os
import re
import subprocess
import sys

import yaml

from conftest import RACINE

FLUX = "roles/prefect_worker/files/routeur_semantique.py"
MODULES = "roles/gatus_preuves/templates/56-modules.yaml.j2"

MAINTENANT = 1797681600          # 2026-12-19T12:00:00Z


def _texte(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def test_cinq_sur_cinq_bat_vert(charger, tmp_path):
    m = charger(FLUX)
    attendu = dict(m.CANARIS)
    battements = []
    res = m.executer({"GATUS_TOKEN": "jeton"}, dossier=str(tmp_path), classifieur=lambda p: attendu[p],
                     pousser=lambda u, e: battements.append((u, e)), maintenant=MAINTENANT)
    assert res["bons"] == 5 and res["sur"] == 5 and not res["panne"]
    assert all(r["ok"] for r in res["resultats"])
    # Relevé écrit (JSON + texte lisible).
    ecrit = json.load(open(tmp_path / "routeur_semantique.json", encoding="utf-8"))
    assert ecrit["bons"] == 5 and (tmp_path / "routeur_semantique.txt").read_text(encoding="utf-8")
    # Battement VERT, sur la bonne clé, jeton en en-tête.
    url, entetes = battements[-1]
    assert "/api/v1/endpoints/modules_canari-routeur-semantique/external?" in url and "success=true" in url
    assert entetes["Authorization"] == "Bearer jeton"


def test_une_phrase_mal_routee_bat_rouge(charger, tmp_path):
    m = charger(FLUX)
    attendu = dict(m.CANARIS)
    premiere = m.CANARIS[0][0]
    battements = []

    def faux(p):
        return "compte" if p == premiere else attendu[p]

    res = m.executer({"GATUS_TOKEN": "j"}, dossier=str(tmp_path), classifieur=faux,
                     pousser=lambda u, e: battements.append(u), maintenant=MAINTENANT)
    # 4/5 : battement ROUGE tout de suite (le SLO compte cette passe en violation).
    assert res["bons"] == 4 and "success=false" in battements[-1]
    assert res["resultats"][0]["route"] == "compte" and not res["resultats"][0]["ok"]


def test_panne_de_construction_leve_et_bat_rouge(charger, tmp_path):
    m = charger(FLUX)
    battements = []

    def casse(env):
        raise OSError("embeddings injoignables")

    res = m.executer({"GATUS_TOKEN": "j"}, dossier=str(tmp_path), constructeur=casse,
                     pousser=lambda u, e: battements.append(u), maintenant=MAINTENANT)
    assert res["panne"] and res["bons"] == 0 and "success=false" in battements[-1]
    assert json.load(open(tmp_path / "routeur_semantique.json", encoding="utf-8"))["panne"]


def test_jeton_gatus_absent_pas_de_battement(charger, tmp_path):
    m = charger(FLUX)
    attendu = dict(m.CANARIS)
    envoyes = []
    res = m.executer({}, dossier=str(tmp_path), classifieur=lambda p: attendu[p],
                     pousser=lambda u, e: envoyes.append(u), maintenant=MAINTENANT)
    assert res["bons"] == 5 and envoyes == [] and "jeton Gatus absent" in res["battement"]


def test_deploiement_file_tour_depuis_git(charger):
    m = charger(FLUX)
    a = m.analyser(["--deployer-nomad", "--pool", "eau"])
    p = m.plan_nomad(a)
    assert p["nom"] == "routeur-semantique-nomad" and p["file"] == "tour" and p["pool"] == "eau"
    assert p["intervalle"] == 900 and p["concurrence"] == 1 and p["etiquettes"] == ["tri"]
    assert p["depot"] == "https://github.com/ocyanbrown-dot/empire-ia-gitops.git" and p["branche"] == "valide"
    assert p["entree"] == FLUX + ":routeur_semantique"
    env = p["variables"]["env"]
    assert set(env) == {"EMPIRE_GATUS_URL", "EMBED_URL"} and env["EMBED_URL"] == m.EMBED
    r = subprocess.run([sys.executable, os.path.join(RACINE, FLUX), "--tester"], capture_output=True, text=True)
    assert r.returncode == 0 and "ROUTEUR_OK" in r.stdout, r.stdout + r.stderr


def test_deploiement_passe_les_adresses_choisies(charger):
    m = charger(FLUX)
    a = m.analyser(["--deployer-nomad", "--pool", "eau", "--gatus", "http://g:2", "--embed", "http://e:1/v1"])
    assert m.plan_nomad(a)["variables"] == {"env": {"EMPIRE_GATUS_URL": "http://g:2", "EMBED_URL": "http://e:1/v1"}}
    assert "job_variables=p[\"variables\"]" in _texte(FLUX)
    assert "0.0.0.0" not in _texte(FLUX)


def test_pas_d_appel_de_llm_ni_de_porte_glm(charger):
    # Tri par le sens : l'encodeur est un modèle d'embedding (nomic), jamais la porte GLM/agentgateway (module 27).
    f = _texte(FLUX)
    assert "nomic-embed-text" in f and "OpenAIEncoder" in f and "IndexedRouter" in f
    # Routage par embeddings seulement : jamais le routeur à LLM de la bibliothèque (DecisionRouter), jamais la porte
    # d'appelants GLM (port 4000 ; les embeddings sont en 4001).
    assert "DecisionRouter" not in f and ":4000" not in f


def test_pose_par_le_role_prefect_worker():
    taches = yaml.safe_load(_texte("roles/prefect_worker/tasks/main.yml"))
    assert any(t.get("ansible.builtin.import_tasks") == "semrouter.yml" for t in taches)
    s = _texte("roles/prefect_worker/tasks/semrouter.yml")
    assert "routeur_semantique.py" in s and "--deployer-nomad" in s and "ROUTEUR_NOMAD" in s and "ROUTEUR_OK" in s
    # Preuve INSTALLÉ : semantic_router s'importe dans le Python de Prefect ; déploiement sur la tour, gated sur le serveur.
    assert "import semantic_router" in s and "inventory_hostname == 'tour'" in s and "prefect_canari_serveur.status" in s
    for opt, var in (("--gatus", "prefect_semrouter_gatus_url"), ("--embed", "prefect_semrouter_embed_url")):
        assert '%s, "{{ %s }}"' % (opt, var) in s, opt
    # Installée avec le worker (uv tool install --with semantic-router), tour seulement (prefect_semrouter_ici).
    mn = _texte("roles/prefect_worker/tasks/main.yml")
    assert "semantic-router==" in mn and "prefect_semrouter_version" in mn and "prefect_semrouter_ici" in mn
    # Sonde centrale du rôle gatus_preuves (clé canari-routeur-semantique, fenêtre 35 min > cadence 15 min).
    modules = _texte(MODULES)
    assert re.search(r"name: canari-routeur-semantique, group: modules, token: \"\$\{GATUS_TOKEN\}\", heartbeat: "
                     r"\{interval: 35m\}", modules)
    # Adresses tirées du maillage (host_vars), jamais une adresse de toutes les interfaces.
    d = _texte("roles/prefect_worker/defaults/main.yml")
    assert "hostvars['vps'].maillage_ip" in [l for l in d.splitlines() if l.startswith("prefect_semrouter_embed_url:")][0]
    assert [l for l in d.splitlines() if l.startswith("prefect_semrouter_gatus_url:")]
    for f in (FLUX, "roles/prefect_worker/defaults/main.yml", "roles/prefect_worker/tasks/semrouter.yml"):
        assert "0.0.0.0" not in _texte(f), f
    assert FLUX in _texte("ci/regles/pieces_depot.txt").splitlines()
