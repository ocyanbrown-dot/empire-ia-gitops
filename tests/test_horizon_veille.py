"""Registre 336, Horizon (veille IA en direct) EN SERVICE : toutes les 4 h, un flux Prefect (pool « eau », file « tour »)
collecte les nouveautés IA sur RSSHub (module 337), écarte les liens déjà vus, note chaque élément neuf (pertinence IA +
fraîcheur), écrit un résumé (etat/horizon_veille.json+.txt) et pousse la sonde Gatus horizon-veille VERTE seulement si la
passe a au moins un élément nouveau. Aucun appel de LLM dans ce palier (code seulement, FOCUS point 1). Fiche :
docs/SLO_MODULES.json numéro 336.

Ces tests n'ont besoin ni du réseau ni de Prefect : RSSHub et Gatus sont des faux injectés. Ils vérifient : la collecte
et le découpage du RSS, la note (IA devant le hors-sujet, récence), le dédoublonnage DANS une passe et ENTRE deux passes
(mémoire etat/horizon_vus.json), la fenêtre qui écarte le trop vieux, l'écriture du résumé, le battement Gatus
horizon-veille, le déploiement Prefect sur la file tour, et la pose par le rôle prefect_worker (sonde centrale du rôle
gatus_preuves, adresses du maillage)."""
import json
import os
import re
import subprocess
import sys

import yaml

from conftest import RACINE

FLUX = "roles/prefect_worker/files/horizon_veille.py"
MODULES = "roles/gatus_preuves/templates/56-modules.yaml.j2"

MAINTENANT = 1797681600          # 2026-12-19T12:00:00Z
RECENT = "Sat, 19 Dec 2026 11:30:00 GMT"
VIEUX = "Mon, 14 Dec 2026 00:00:00 GMT"   # plus de 72 h avant MAINTENANT


def _texte(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def _rss(items):
    corps = "".join(
        "<item><title><![CDATA[%s]]></title><link>%s</link><guid>%s</guid><pubDate>%s</pubDate></item>"
        % (t, li, g, pd) for t, li, g, pd in items)
    return ("<rss><channel>%s</channel></rss>" % corps).encode("utf-8")


TROIS = [("New open-weight LLM beats GPT on reasoning", "https://x/1", "g1", RECENT),
         ("A beaver dam in Ontario", "https://x/2", "g2", RECENT),
         ("Anthropic releases a new Claude model", "https://x/3", "g3", RECENT)]


def test_collecte_note_et_resume_une_passe(charger, tmp_path):
    m = charger(FLUX)
    battements = []

    res = m.executer({"GATUS_TOKEN": "jeton"}, dossier=str(tmp_path), lecteur=lambda u: _rss(TROIS),
                     pousser=lambda u, e: battements.append((u, e)), maintenant=MAINTENANT, routes=["/hackernews"])
    assert res["causes"] == [] and res["lus"] == 3 and res["nouveaux"] == 3
    # L'IA passe devant le castor ; les deux éléments IA d'abord, trié par note.
    assert "LLM" in res["items"][0]["titre"] and res["items"][0]["note"] > res["items"][-1]["note"]
    assert res["items"][-1]["titre"].startswith("A beaver") and res["items"][-1]["note"] < res["items"][1]["note"]
    assert set(res["items"][0]["mots"]) >= {"llm", "gpt", "reasoning"}
    # Résumé écrit (JSON + texte lisible par Hermes).
    ecrit = json.load(open(tmp_path / "horizon_veille.json", encoding="utf-8"))
    assert ecrit["nouveaux"] == 3 and (tmp_path / "horizon_veille.txt").read_text(encoding="utf-8")
    # Battement VERT (au moins un neuf), sur la bonne clé, jeton en en-tête.
    url, entetes = battements[-1]
    assert "/api/v1/endpoints/modules_horizon-veille/external?" in url and "success=true" in url
    assert entetes["Authorization"] == "Bearer jeton"


def test_un_lien_deja_vu_n_est_jamais_recompte(charger, tmp_path):
    m = charger(FLUX)
    battements = []

    def passe(quand):
        return m.executer({"GATUS_TOKEN": "j"}, dossier=str(tmp_path), lecteur=lambda u: _rss(TROIS),
                          pousser=lambda u, e: battements.append(u), maintenant=quand, routes=["/hackernews"])
    p1 = passe(MAINTENANT)
    p2 = passe(MAINTENANT + 60)
    assert p1["nouveaux"] == 3 and "success=true" in battements[0]
    # 2e passe, mêmes liens : 0 nouveau (mémoire etat/horizon_vus.json), battement ROUGE tout de suite.
    assert p2["nouveaux"] == 0 and p2["lus"] == 3 and "success=false" in battements[-1]
    vus = json.load(open(tmp_path / "horizon_vus.json", encoding="utf-8"))["vus"]
    assert set(vus) == {"g1", "g2", "g3"}


def test_doublon_dans_une_passe_ne_compte_qu_une_fois(charger, tmp_path):
    m = charger(FLUX)
    res = m.executer({"GATUS_TOKEN": "j"}, dossier=str(tmp_path), lecteur=lambda u: _rss(TROIS[:1] + TROIS[:1]),
                     pousser=lambda u, e: None, maintenant=MAINTENANT, routes=["/hackernews"])
    assert res["lus"] == 1 and res["nouveaux"] == 1   # même guid g1 deux fois


def test_route_en_echec_donne_une_cause_mais_garde_les_autres(charger, tmp_path):
    m = charger(FLUX)

    def lecteur(url):
        if url.endswith("/ask"):
            raise OSError("refused")
        return _rss(TROIS)

    res = m.executer({"GATUS_TOKEN": "j"}, dossier=str(tmp_path), lecteur=lecteur, pousser=lambda u, e: None,
                     maintenant=MAINTENANT, routes=["/hackernews", "/ask"])
    assert res["nouveaux"] == 3 and any("/ask" in c for c in res["causes"])


def test_toutes_les_routes_muettes_donnent_un_battement_rouge(charger, tmp_path):
    m = charger(FLUX)
    battements = []

    def casse(url):
        raise OSError("refused")

    res = m.executer({"GATUS_TOKEN": "j"}, dossier=str(tmp_path), lecteur=casse,
                     pousser=lambda u, e: battements.append(u), maintenant=MAINTENANT, routes=["/hackernews"])
    assert res["lus"] == 0 and res["nouveaux"] == 0 and res["causes"]
    assert "success=false" in battements[-1]
    assert json.load(open(tmp_path / "horizon_veille.json", encoding="utf-8"))["causes"]


def test_la_fenetre_ecarte_le_trop_vieux(charger, tmp_path):
    m = charger(FLUX)
    items = [TROIS[0], ("Old AI news", "https://x/9", "g9", VIEUX)]
    res = m.executer({"GATUS_TOKEN": "j"}, dossier=str(tmp_path), lecteur=lambda u: _rss(items),
                     pousser=lambda u, e: None, maintenant=MAINTENANT, routes=["/hackernews"])
    assert res["lus"] == 1 and [it["cle"] for it in res["items"]] == ["g1"]   # g9 (plus de 72 h) écarté


def test_note_pertinence_ia_et_fraicheur(charger):
    m = charger(FLUX)
    ia, mots = m.score({"titre": "A new LLM and agentic reasoning benchmark", "date": MAINTENANT}, MAINTENANT)
    hors, _ = m.score({"titre": "A beaver dam in Ontario", "date": MAINTENANT}, MAINTENANT)
    assert ia > hors and {"llm", "reasoning", "benchmark", "agentic"} <= set(mots)
    frais, _ = m.score({"titre": "neutre", "date": MAINTENANT}, MAINTENANT)
    vieux, _ = m.score({"titre": "neutre", "date": MAINTENANT - 20 * 3600}, MAINTENANT)
    assert frais > vieux   # le plus récent est mieux noté, à pertinence égale


def test_deploiement_file_tour_depuis_git(charger):
    m = charger(FLUX)
    a = m.analyser(["--deployer-nomad", "--pool", "eau"])
    p = m.plan_nomad(a)
    assert p["nom"] == "horizon-nomad" and p["file"] == "tour" and p["pool"] == "eau"
    assert p["intervalle"] == 14400 and p["concurrence"] == 1 and p["etiquettes"] == ["veille"]
    assert p["depot"] == "https://github.com/ocyanbrown-dot/empire-ia-gitops.git" and p["branche"] == "valide"
    assert p["entree"] == FLUX + ":horizon_veille"
    env = p["variables"]["env"]
    # RSSHUB_URL n'est PAS une variable du déploiement : RSSHub est découplé vers le maillage, son adresse vient de
    # l'environnement du worker (service Nomad « rsshub », nomadService).
    assert set(env) == {"EMPIRE_GATUS_URL", "HORIZON_ROUTES"}
    assert "/hackernews" in env["HORIZON_ROUTES"]
    r = subprocess.run([sys.executable, os.path.join(RACINE, FLUX), "--tester"], capture_output=True, text=True)
    assert r.returncode == 0 and "HORIZON_OK" in r.stdout, r.stdout + r.stderr


def test_deploiement_passe_les_adresses_choisies(charger):
    m = charger(FLUX)
    a = m.analyser(["--deployer-nomad", "--pool", "eau", "--gatus", "http://g:2", "--routes", "/a,/b"])
    assert m.plan_nomad(a)["variables"] == {"env": {"EMPIRE_GATUS_URL": "http://g:2", "HORIZON_ROUTES": "/a,/b"}}
    assert "job_variables=p[\"variables\"]" in _texte(FLUX)
    assert "0.0.0.0" not in _texte(FLUX)


def test_pose_par_le_role_prefect_worker():
    taches = yaml.safe_load(_texte("roles/prefect_worker/tasks/main.yml"))
    assert any(t.get("ansible.builtin.import_tasks") == "horizon.yml" for t in taches)
    h = _texte("roles/prefect_worker/tasks/horizon.yml")
    assert "horizon_veille.py" in h and "--deployer-nomad" in h and "HORIZON_NOMAD" in h and "HORIZON_OK" in h
    # Déploiement sur la tour seulement (la mémoire des vus y est), gated sur le serveur Prefect.
    assert "inventory_hostname == 'tour'" in h and "prefect_canari_serveur.status" in h
    for opt, var in (("--gatus", "prefect_horizon_gatus_url"), ("--routes", "prefect_horizon_routes")):
        assert '%s, "{{ %s }}"' % (opt, var) in h, opt
    # RSSHub découplé vers le maillage : son adresse n'est plus passée par le déploiement, elle vient de l'environnement
    # du worker, posée par le job prefect-worker à partir du service Nomad « rsshub » (nomadService).
    assert "--rsshub" not in h and "prefect_horizon_rsshub_url" not in h
    worker = _texte("nomad/jobs/prefect-worker.nomad.hcl")
    assert 'nomadService "rsshub"' in worker and "RSSHUB_URL=http://" in worker
    # Sonde centrale du rôle gatus_preuves (clé modules_horizon-veille, fenêtre 5 h > cadence 4 h).
    modules = _texte(MODULES)
    assert re.search(r"name: horizon-veille, group: modules, token: \"\$\{GATUS_TOKEN\}\", heartbeat: "
                     r"\{interval: 5h\}", modules)
    # Adresses tirées du maillage (host_vars), jamais une adresse de toutes les interfaces.
    d = _texte("roles/prefect_worker/defaults/main.yml")
    assert "hostvars['vps'].maillage_ip" in [l for l in d.splitlines() if l.startswith("prefect_horizon_gatus_url:")][0]
    assert [l for l in d.splitlines() if l.startswith("prefect_horizon_routes:")] and "/hackernews" in d
    for f in (FLUX, "roles/prefect_worker/defaults/main.yml", "roles/prefect_worker/tasks/horizon.yml"):
        assert "0.0.0.0" not in _texte(f), f
    assert FLUX in _texte("ci/regles/pieces_depot.txt").splitlines()
