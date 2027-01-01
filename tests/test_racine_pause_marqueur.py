"""Pause de la réconciliation root par fichier-marqueur, plus par désactivation de la minuterie (31/12).

Avant (19/12 au 31/12) : la pause se faisait en désactivant la minuterie (`systemctl disable`), qui est alors
restée morte 11 jours sans alarme — chicken-and-egg : le rôle est root-tagué, donc seul le passage root l'applique,
mais c'est justement la minuterie désactivée qui lance ce passage. Après : la minuterie reste toujours active
(drop-in Upholds sur multi-user.target), et la pause passe par un marqueur que le script lit pour ne faire qu'un
battement vert, sans rien appliquer. Voir erreurs_connues/gitops_racine.md.
"""
import os
import re
import subprocess

import yaml

from conftest import RACINE

GABARIT = "roles/gitops_racine/templates/empire-gitops-racine.sh.j2"


def _lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def test_defaut_du_marqueur_de_pause():
    defauts = yaml.safe_load(_lire("roles/gitops_racine/defaults/main.yml"))
    assert defauts["gitops_racine_pause_marqueur"] == "/etc/empire-ia/gitops-racine.pause"


def test_drop_in_upholds_et_minuterie_toujours_active():
    """La minuterie ne peut plus être désactivée en silence : drop-in Upholds + activation inconditionnelle."""
    upholds = _lire("roles/gitops_racine/templates/empire-gitops-racine-upholds.conf.j2")
    assert "Upholds=empire-gitops-racine.timer" in upholds
    taches = yaml.safe_load(_lire("roles/gitops_racine/tasks/main.yml"))
    poses = [t for t in taches if isinstance(t.get("ansible.builtin.template"), dict)
             and "multi-user.target.d" in str(t["ansible.builtin.template"].get("dest", ""))]
    assert poses, "drop-in Upholds absent des tâches"
    svc = [t["ansible.builtin.systemd_service"] for t in taches
           if isinstance(t.get("ansible.builtin.systemd_service"), dict)
           and t["ansible.builtin.systemd_service"].get("name") == "empire-gitops-racine.timer"]
    assert svc, "tâche systemd_service de la minuterie absente"
    for s in svc:
        assert s.get("enabled") is True and s.get("state") == "started"
        assert "stopped" not in str(s.get("state"))


def test_marqueur_present_fait_un_battement_vert_sans_appliquer(tmp_path):
    """Comportement : marqueur présent -> `alerte true` (vert) + `fin` + exit 0 AVANT toute application."""
    gabarit = _lire(GABARIT)
    garde = re.search(r'(if \[ -e "\{\{ gitops_racine_pause_marqueur \}\}" \]; then.*?\nfi)', gabarit, re.S)
    assert garde, "garde de pause absente du script"
    marqueur = str(tmp_path / "pause")
    trace = str(tmp_path / "trace")
    bloc = garde.group(1).replace("{{ gitops_racine_pause_marqueur }}", marqueur)
    harnais = (
        "set -uo pipefail\n"
        "r() { :; }\n"
        'alerte() { echo "ALERTE=$1" >> "' + trace + '"; }\n'
        'fin() { echo "FIN=$1" >> "' + trace + '"; }\n'
    )
    sentinelle = '\necho "APPLIQUE" >> "' + trace + '"\n'
    script = harnais + bloc + sentinelle
    # Marqueur présent : battement vert, fin "en pause", exit 0, rien appliqué.
    open(marqueur, "w").close()
    open(trace, "w").close()
    rc = subprocess.run(["bash", "-c", script]).returncode
    contenu = open(trace, encoding="utf-8").read()
    assert rc == 0
    assert "ALERTE=true" in contenu and "FIN=en pause" in contenu and "APPLIQUE" not in contenu
    # Marqueur absent : la garde est fausse, on atteint l'application.
    os.unlink(marqueur)
    open(trace, "w").close()
    subprocess.run(["bash", "-c", script], check=True)
    assert "APPLIQUE" in open(trace, encoding="utf-8").read()
