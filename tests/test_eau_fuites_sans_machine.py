"""[R-18] preuve de Nomad par défaut (coordination 18/12 22:46Z, Ocyan « si oui, go. Charge-le à 85% maximum ») :
le scan TruffleHog quotidien du dépôt public tourne sans machine imposée. Le déploiement Prefect ne nomme aucune
machine : son code vient du dépôt Git (branche valide), il n'a aucune variable propre à une machine et il est posé sur
la file « nomad » du pool eau. Cette file n'est écoutée que par les workers Prefect que Nomad a posés (job system
prefect-worker), sur toute machine du groupe default sauf le VPS, que le plafond d'Ocyan garde sous 30 % (18/12
19:23Z) : le gros calcul partagé n'y va pas. Le calcul de TruffleHog est borné à 85 % des cœurs de la machine qui
l'exécute (--concurrency), car le pilote raw_exec de Nomad ne plafonne pas le CPU sous Windows."""
import json
import os
import re

import yaml

from conftest import RACINE

FLUX = "roles/prefect_worker/files/fuites_depot.py"
JOB = "nomad/jobs/prefect-worker.nomad.hcl"


def _texte(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def _groupes(job):
    """Nom du groupe -> son texte, jusqu'au groupe suivant."""
    morceaux = re.split(r'(?m)^  group "([^"]+)" \{', job)
    return {morceaux[i]: morceaux[i + 1] for i in range(1, len(morceaux), 2)}


def test_file_nomad_ecoutee_partout_sauf_sur_le_vps():
    g = _groupes(_texte(JOB))
    assert set(g) == {"linux", "conteneur", "vps", "windows"}
    for nom in ("linux", "conteneur", "windows"):
        assert '"--work-queue", "nomad"' in g[nom], nom
        assert '"--work-queue", "commun"' in g[nom], nom
    assert '"--work-queue", "nomad"' not in g["vps"]
    assert re.search(r'attribute = "\$\{meta\.prefect_file\}"\s*operator\s*=\s*"!="\s*value\s*=\s*"vps"', g["linux"])
    assert re.search(r'attribute = "\$\{meta\.prefect_file\}"\s*value\s*=\s*"vps"', g["vps"])


def test_worker_windows_trouve_git_et_trufflehog_sans_interpolation():
    w = _groupes(_texte(JOB))["windows"]
    env = re.search(r"(?s)env \{(.*?)\}", w).group(1)
    assert 'EMPIRE_TRUFFLEHOG  = "C:\\\\empire-ia\\\\outils\\\\trufflehog\\\\trufflehog.exe"' in env
    assert 'EMPIRE_GIT_DOSSIER = "C:\\\\empire-ia\\\\outils\\\\mingit\\\\cmd"' in env
    chemin = re.search(r'PATH\s*=\s*"([^"]+)"', env).group(1)
    # Nomad n'interpole pas ${env["PATH"]} dans le bloc env (vérifié avec Nomad 1.10.5) : chemin écrit en entier.
    assert "${" not in chemin and chemin.startswith("C:\\\\empire-ia\\\\outils\\\\mingit\\\\cmd;")
    assert "C:\\\\Windows\\\\System32" in chemin


def test_trufflehog_borne_a_85_pourcent_des_coeurs(charger):
    m = charger(FLUX)
    assert m.concurrence(8) == 6 and m.concurrence(4) == 3 and m.concurrence(1) == 1 and m.concurrence(None) == 1
    c = m.commande("trufflehog")
    assert "--concurrency=%d" % m.concurrence(os.cpu_count()) in c


def test_deploiement_sans_machine_depuis_git(charger):
    m = charger(FLUX)
    a = m.analyser(["--deployer-nomad", "--pool", "eau"])
    assert a.deployer_nomad and a.pool == "eau"
    p = m.plan_nomad(a)
    assert p["nom"] == "fuites-depot-nomad" and p["file"] == "nomad" and p["intervalle"] == 86400
    assert p["depot"] == "https://github.com/ocyanbrown-dot/empire-ia-gitops.git" and p["branche"] == "valide"
    assert p["entree"] == "roles/prefect_worker/files/fuites_depot.py:fuites_depot"
    assert p["concurrence"] == 1 and "job_variables" not in p
    assert p["premiere_cle"].startswith("fuites-depot-nomad-premiere-")


def test_deploye_par_la_tour_dans_le_role_prefect_worker():
    with open(os.path.join(RACINE, "roles/prefect_worker/tasks/main.yml"), encoding="utf-8") as f:
        taches = yaml.safe_load(f)
    t = [x for x in taches if "--deployer-nomad" in json.dumps(x)]
    assert len(t) == 1
    assert "inventory_hostname == 'tour'" in t[0]["when"] and "FUITES_NOMAD" in t[0]["failed_when"]
    assert t[0]["environment"]["PREFECT_API_URL"] == "{{ prefect_api_url }}"
