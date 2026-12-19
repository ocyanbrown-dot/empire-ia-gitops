"""Suite du retrait d'eau_cause.py (oui d'Ocyan 19/12 16:01Z, « règle moi ça… Donc oui », issue #19). Lu sur le VPS à
11:21 ET : eau_cause.py écrivait aussi etat/eau_cause_<machine>.json (écrit à 11:15 ET), que le retrait du dépôt
laissait figé ; et la fiche 317 (« Mesure du processeur par unité ») mesurait encore l'âge de ces fichiers.
Rouge sur main : le .json reste, la fiche 317 n'est pas retirée."""
import json
import os

import yaml

from conftest import RACINE


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def test_tous_les_releves_figes_retires():
    taches = yaml.safe_load(lire("roles", "eau_top", "tasks", "main.yml"))
    t = [x for x in taches if x["name"].startswith("Relevés figés de eau_cause.py retirés")][0]
    assert t["ansible.builtin.file"]["path"] == "{{ dossier_empire }}/etat/{{ item }}"
    attendus = {"eau_cause_{{ inventory_hostname }}.txt", "eau_cause_{{ inventory_hostname }}.json",
                "eau_pointes_{{ inventory_hostname }}.txt"}
    assert set(t["loop"]) == attendus


def test_fiche_317_retiree():
    f = {m["numero"]: m for m in json.loads(lire("docs", "SLO_MODULES.json"))["modules"]}[317]
    assert "16:01Z" in f.get("retire", "") and "cAdvisor" in f["retire"]
