"""Oui écrit d'Ocyan 19/12 07:04Z : « Oui, on retire les 2 premiers [...] Donc, oui, pour les fichiers du deuxième
worker. Oui, pour la ligne qui vérifie Phoenix. Parce que de toute manière, Phoenix, on l'a même pas. »

1. Fichiers du 2e worker Prefect (prefect-worker-claude-tache, issue #217) : son unité est déjà arrêtée (PR #269) ;
   le fichier d'unité part, l'historique de ~/empire-ia et de ce dépôt le garde. Le job Nomad prefect-worker le remplace.
2. Ligne Phoenix des pointeurs de lots : `"9": "l09-trace-phoenix"` dans ~/empire-ia/vole/lot-1-10/pointer.sh (Phoenix
   retiré le 16/12, registre 62 ; sa sonde Gatus l09-phoenix-http est déjà retirée).

Rouge sur main : le fichier d'unité n'est pas dans les fichiers retirés, aucune ligne n'est retirée d'un pointeur.
"""
import os
import re

import yaml

from conftest import RACINE


def _yaml(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return yaml.safe_load(f)


def test_fichier_du_worker_claude_tache_retire():
    v = _yaml("host_vars", "vps.yml")
    assert "prefect-worker-claude-tache.service" in v["modules_retires_fichiers_utilisateur"]
    assert "prefect-worker-claude-tache.service" in v["modules_retires_decides_utilisateur"]


def test_ligne_phoenix_retiree_du_pointeur():
    v = _yaml("host_vars", "vps.yml")
    lignes = v["modules_retires_lignes"]
    phoenix = [l for l in lignes if l["fichier"].endswith("vole/lot-1-10/pointer.sh")]
    assert len(phoenix) == 1
    texte = 'NOMS = {"1": "l01-rag-llamaindex", "8": "l08-routage-litellm", "9": "l09-trace-phoenix", "10": "l10-roles-crewai"}'
    apres = re.sub(phoenix[0]["motif"], "", texte)
    assert "l09" not in apres and '"8": "l08-routage-litellm", "10": "l10-roles-crewai"' in apres
    taches = _yaml("roles", "modules_retires", "tasks", "main.yml")
    t = [x for x in taches if "ansible.builtin.replace" in x]
    assert t and t[0]["loop"] == "{{ modules_retires_lignes }}"
    assert _yaml("roles", "modules_retires", "defaults", "main.yml")["modules_retires_lignes"] == []
