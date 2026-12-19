"""Chantier zéro maison (Ocyan 19/12 05:57Z, issue #19) : l'inventaire des pièces maison doit voir celles qui tournent.

Relevé du 19/12 entre 05:48Z et 06:20Z (etat/eau_cause_vps.txt, etat/swap_vps.txt, etat/pieces_maison.md) : le rôle
inventaire_maison compte 7 pièces actives, mais il ne lit pas ~/empire-ia/vole ni /opt/porte. Y tournent pourtant
vole/routeur_semantique.py (1,37 Gio de swap, le 1er du VPS), vole/lot-*/pointer.sh, vole/mcp-duet/generer_masque.py
et /opt/porte/porte_proxy.py. Et docs/PIECES_MAISON.md range routeur_semantique.py sous `routeur_*` (claude-code-router)
au lieu de vLLM Semantic Router (registre 306, décidé), et eau_cause.py sous `*` (« à désigner ») ; son remplaçant est cAdvisor (oui d'Ocyan 19/12 06:14Z, PR #288).

Rouge sur main : ni vole ni /opt/porte dans les racines, familles fausses ou absentes. Vert : les racines y sont, les
dépôts officiels copiés sous vole/ (« propriétaire__dépôt ») et les venvs sont écartés, chaque pièce a son remplaçant.
"""
import fnmatch
import os
import re

import yaml

from conftest import RACINE


def _lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def _famille(nom):
    for l in _lire("docs", "PIECES_MAISON.md").splitlines():
        m = re.match(r"^\| `([^`]+)` \| ([^|]*) \| ([^|]*) \| ([^|]*) \|", l)
        if m and fnmatch.fnmatch(nom, m.group(1)):
            return m.group(3)
    return ""


def test_vole_et_opt_porte_lus_par_l_inventaire():
    d = yaml.safe_load(_lire("roles", "inventaire_maison", "defaults", "main.yml"))
    assert "empire-ia/vole" in d["inventaire_maison_racines_vole"]
    assert d["inventaire_maison_vole_profondeur"] == 2
    assert "/opt/porte" in d["inventaire_maison_racines_systeme"]
    taches = _lire("roles", "inventaire_maison", "tasks", "linux.yml")
    # Les dépôts officiels copiés (propriétaire__dépôt) et les venvs ne sont pas des pièces maison.
    assert "inventaire_maison_vole_ecartes" in taches
    ecartes = d["inventaire_maison_vole_ecartes"]
    assert any(re.search(e, "/home/g/empire-ia/vole/PrefectHQ__prefect/setup.py") for e in ecartes)
    assert any(re.search(e, "/home/g/empire-ia/vole/_venvs/x/bin/activate.sh") for e in ecartes)
    assert not any(re.search(e, "/home/g/empire-ia/vole/routeur_semantique.py") for e in ecartes)
    assert not any(re.search(e, "/home/g/empire-ia/vole/lot-41-50/pointer.sh") for e in ecartes)


def test_chaque_piece_qui_tourne_a_son_remplacant():
    assert "vllm-project/semantic-router" in _famille("routeur_semantique.py")
    assert "cAdvisor" in _famille("eau_cause.py")
    assert "gitleaks" in _famille("generer_masque.py")
    assert "gitleaks" in _famille("masque_gitleaks.py")
    assert "Gatus" in _famille("pointer.sh") and "Gatus" in _famille("pointer_prod.sh")
    assert "agentgateway" in _famille("porte_proxy.py")


def test_remplacant_d_eau_cause_le_meme_partout():
    exc = _lire("ci", "regles", "hors_nomad_exceptions.txt")
    lignes = [l for l in exc.splitlines() if "eau-cause" in l]
    assert lignes and all("cAdvisor" in l and "process-exporter" not in l for l in lignes)
