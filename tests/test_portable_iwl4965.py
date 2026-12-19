"""portable1 (carte Intel 4965AGN, pilote iwl4965) : console du noyau inondée le 19/12 (2528 lignes en 30 min à 23:22Z)
de « BUG_ON idx doesn't match seq control » et « Received BA when not expected ». Défaut connu du microcode dans
l'agrégation 802.11n (accusés de réception par blocs) ; réglage officiel du pilote : options iwl4965 11n_disable=1
(modinfo -p iwl4965). Posé seulement là où le module est chargé, puis le module est rechargé et le réglage relu.
Rouge sur main : rien ne pose ce réglage."""
import yaml

from conftest import RACINE

ROLE = RACINE + "/roles/alimentation_portable"


def _taches(fichier):
    return yaml.safe_load(open(fichier, encoding="utf-8")) or []


def test_iwl4965_sans_agregation_11n_seulement_sur_sa_carte():
    taches = _taches(ROLE + "/tasks/main.yml")
    pose = [t for t in taches if (t.get("ansible.builtin.copy") or {}).get("dest") == "/etc/modprobe.d/iwl4965.conf"]
    assert len(pose) == 1, "réglage modprobe de iwl4965 absent"
    t = pose[0]
    assert "options iwl4965 11n_disable=1" in t["ansible.builtin.copy"]["content"]
    assert "/sys/module/iwl4965" in yaml.safe_dump(taches) and "stat.exists" in str(t.get("when"))
    assert "Recharger iwl4965" in str(t.get("notify"))
    gestionnaires = yaml.safe_dump(_taches(ROLE + "/handlers/main.yml"))
    assert "modprobe -r iwl4965" in gestionnaires and "wait_for_connection" in gestionnaires
    # le réglage est relu dans le noyau après le rechargement (preuve, pas seulement le fichier)
    assert "/sys/module/iwl4965/parameters/11n_disable" in open(ROLE + "/tasks/main.yml", encoding="utf-8").read()
