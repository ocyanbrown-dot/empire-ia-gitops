"""Fiche 9, gitleaks : il tourne à chaque passage d'etat_runtime, mais sa preuve nommait la sonde gitleaks-canari, jamais
posée, donc le module restait DÉCIDÉ (19/12 13:41Z). gitleaks peut rendre 0 sans avoir rien relu (gitleaks/gitleaks
#2129, #2281, #1464) : la preuve est un canari, un faux jeton AWS tiré au hasard dans l'index d'un dépôt de test, que
« gitleaks git --staged » doit refuser (code 1), écrit au collecteur textfile officiel de node_exporter et lu par
Prometheus. Rouge sur main : aucun canari, aucune mesure, la fiche lit une sonde inexistante."""
import json
import os

import yaml

from conftest import RACINE


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def test_canari_rejoue_le_chemin_du_commit_et_ecrit_au_collecteur_textfile():
    main = yaml.safe_load(lire("roles/etat_runtime/tasks/main.yml"))
    assert any(t.get("ansible.builtin.import_tasks") == "canari.yml" for t in main)
    taches = yaml.safe_load(lire("roles/etat_runtime/tasks/canari.yml"))[0]
    corps = taches["block"]
    lance = [t for t in corps if "ansible.builtin.command" in t and "etat_runtime_gitleaks" in str(t)][0]
    assert lance["ansible.builtin.command"]["argv"][1:3] == ["git", "--staged"]
    ecrit = [t for t in corps if t.get("ansible.builtin.copy", {}).get("dest") == "{{ etat_runtime_textfile }}"][0]
    assert "empire_gitleaks_canari_rc" in ecrit["ansible.builtin.copy"]["content"]
    assert ecrit["ansible.builtin.copy"]["unsafe_writes"] is True
    faux = [t for t in corps if "canari.env" in str(t.get("ansible.builtin.copy", {}))][0]
    assert faux["no_log"] is True and "AKIA" in faux["ansible.builtin.copy"]["content"]
    assert "always" in taches
    d = yaml.safe_load(lire("roles/etat_runtime/defaults/main.yml"))
    assert d["etat_runtime_textfile"].endswith("/empire_gitleaks.prom")
    assert "empire_gitleaks.prom" in lire("roles/node_exporter/tasks/main.yml")


def test_fiche_9_lit_le_canari_dans_prometheus():
    f = {m["numero"]: m for m in json.loads(lire("docs/SLO_MODULES.json"))["modules"]}[9]
    p = json.dumps(f["preuve"])
    assert "gatus" not in p and "empire_gitleaks_canari_rc" in p and "empire_gitleaks_canari_horodatage" in p
    assert "=~" not in p and "or vector(1)" not in p
    assert "== 1" in f["preuve"]["canari"]["promql"]
    assert not f["sli_requete"].startswith("sonde à poser")
