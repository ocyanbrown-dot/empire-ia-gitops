"""Fin de la bascule de la file « portable » (19/12, Ocyan « je dis oui »).

Journal du worker portable_linux-docker (allocation Nomad 887f4696, lu le 19/12 22:30Z) : 30 exécutions de la file
portable plantées (Crashed) en « No such file or directory: '/tmp/…prefect/C:\\empire-ia\\prefect\\canari' » (24) et
« …\\secrets » (6). Deux workers écoutaient la file portable : celui du portable Windows (groupe windows du job
prefect-worker) et celui, Docker, de l'Ubuntu du portable (groupe conteneur). Les déploiements canari-portable et
fuites-depot-portable portaient les dossiers C:\\ du Windows ; le conteneur n'a aucun dossier de flux. Ces plantages
tenaient le budget de prefect-flux-finis (fiche 19) épuisé.

Remède : le worker Windows quitte la file portable (il garde commun et nomad, code tiré du dépôt) ; les deux
déploiements de la file portable tirent leur code du dépôt (git_clone, branche valide) et sont posés par la tour ; le
rôle portable_windows ne les redéploie plus avec des chemins C:\\.
"""
import json
import os
import re

import yaml

from conftest import RACINE

JOB = "nomad/jobs/prefect-worker.nomad.hcl"
CANARI = "roles/prefect_worker/files/canari_prefect.py"
FUITES = "roles/prefect_worker/files/fuites_depot.py"


def _texte(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def _yaml(chemin):
    return yaml.safe_load(_texte(chemin))


def _groupe(texte, nom):
    i = texte.index('group "%s" {' % nom)
    j, n = texte.index("{", i) + 1, 1
    while n:
        n += {"{": 1, "}": -1}.get(texte[j], 0)
        j += 1
    return texte[i:j]


def _args(groupe):
    return re.search(r"(?s)args\s*=\s*\[(.*?)\]", groupe).group(1)


def test_un_seul_worker_sur_la_file_portable():
    job = _texte(JOB)
    assert '"${meta.prefect_file}"' not in _args(_groupe(job, "windows")), "le worker Windows écoute encore sa file"
    assert '"commun"' in _args(_groupe(job, "windows")) and '"nomad"' in _args(_groupe(job, "windows"))
    assert '"${meta.prefect_file}"' in _args(_groupe(job, "conteneur"))


def test_portable_windows_ne_deploie_plus_avec_des_chemins_windows():
    taches = json.dumps(_yaml("roles/portable_windows/tasks/prefect.yml"), ensure_ascii=False)
    assert not re.search(r'"canari_prefect\.py", "--deployer"', taches)
    assert not re.search(r'"fuites_depot\.py", "--deployer"', taches)


def test_la_tour_deploie_la_file_portable_depuis_le_depot():
    taches = _yaml("roles/prefect_worker/tasks/main.yml")
    t = [x for x in taches if "file portable" in x.get("name", "") and "dépôt" in x.get("name", "")]
    assert t, "aucun déploiement de la file portable depuis le dépôt"
    argvs = [i["argv"] for i in t[0]["loop"]]
    assert ["canari_prefect.py", "--deployer", "--depot", "--pool", "{{ prefect_pool }}", "--file", "portable"] in argvs
    assert ["fuites_depot.py", "--deployer", "--depot", "--pool", "{{ prefect_pool }}", "--file", "portable"] in argvs
    assert "inventory_hostname == 'tour'" in t[0]["when"]


def test_canari_depuis_le_depot(charger):
    m = charger(CANARI)
    a = m.analyser(["--deployer", "--depot", "--pool", "eau", "--file", "portable"])
    assert a.depot and a.dossier is None and a.file == "portable"
    assert m.BRANCHE == "valide" and m.DEPOT.endswith("/empire-ia-gitops.git")
    fichier, fonction = (m.CHEMIN_DEPOT + m.ENTREE).split(":")
    assert fichier == CANARI and "def %s(" % fonction in _texte(fichier)
    # Sans --depot, le dossier reste obligatoire (VPS, tour : canari local inchangé).
    try:
        m.analyser(["--deployer", "--pool", "eau", "--file", "tour"])
        assert False, "--dossier devrait être demandé sans --depot"
    except SystemExit:
        pass


def test_scan_des_secrets_depuis_le_depot(charger):
    m = charger(FUITES)
    a = m.analyser(["--deployer", "--depot", "--pool", "eau", "--file", "portable"])
    assert a.depot and m.variables_job(a) == {"env": {}}  # trufflehog et git dans le PATH du conteneur
    assert m.ENTREE_DEPOT.split(":")[0] == FUITES
