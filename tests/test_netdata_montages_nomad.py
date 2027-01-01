"""29/12 (#893), tour : 19 794 des 20 349 alarmes de Netdata portaient sur des montages sous /opt/nomad/data/alloc, et
netdata.service prenait environ 1,1 cœur sur 4 (SloBudgetEauTourSous85). Le rôle écarte ces montages.
Rouge sur main : le rôle ne pose aucune exclusion."""
import fnmatch
import os

import yaml
from conftest import RACINE

ROLE = os.path.join(RACINE, "roles", "netdata")
# DEFAULT_EXCLUDED_PATHS de netdata v2.13.2, src/collectors/diskspace.plugin/plugin_diskspace.c.
DEFAUT = ("/dev /dev/shm /proc/* /sys/* /var/run/user/* /run/lock /run/user/* /snap/* /var/lib/docker/* "
          "/var/lib/containers/storage/* /run/credentials/* /run/containerd/* /rpool /rpool/*").split()


def _lire(*chemin):
    with open(os.path.join(ROLE, *chemin), encoding="utf-8") as f:
        return yaml.safe_load(f)


def test_les_montages_nomad_sont_ecartes_et_le_defaut_garde():
    exclus = _lire("defaults", "main.yml")["netdata_chemins_exclus"]
    montage = "/opt/nomad/data/alloc/0fd6416d/prometheus/secrets"
    assert any(fnmatch.fnmatch(montage, m) for m in exclus)
    assert set(DEFAUT) <= set(exclus)
    for surveille in ("/", "/mnt/hdd", "/boot/efi", "/opt/nomad/data"):
        assert not any(fnmatch.fnmatch(surveille, m) for m in exclus), surveille


def test_le_reglage_est_pose_sur_la_tour_seulement():
    inclus = [t for t in _lire("tasks", "main.yml") if t.get("ansible.builtin.import_tasks") == "montages.yml"]
    assert len(inclus) == 1
    quand = " ".join(str(c) for c in inclus[0]["when"])
    assert "inventory_hostname == 'tour'" in quand and "netdata_etc.stat.exists" in quand


def test_le_bloc_vise_le_greffon_et_relance_netdata():
    tache = _lire("tasks", "montages.yml")[0]
    bloc = tache["ansible.builtin.blockinfile"]
    assert bloc["path"] == "/etc/netdata/netdata.conf"
    assert "[plugin:proc:diskspace]" in bloc["block"] and "exclude space metrics on paths = " in bloc["block"]
    relance = [h for h in _lire("handlers", "main.yml") if h["name"] == tache["notify"]]
    assert relance and relance[0]["ansible.builtin.systemd_service"]["state"] == "restarted"
