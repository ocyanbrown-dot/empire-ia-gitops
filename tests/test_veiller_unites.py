"""Veilleur d'unités — actionneur indépendant du cerveau (MAPE-K Execute, FOCUS point 2 « squelette au maximum »).

Le moteur d'actionneurs (empire.remediation -> remedier_unite) est prouvé mais son seul déclencheur était Hermès
(gestes NATS). Hermès dormant -> moteur dormant. Ce chantier le rend AUTONOME : règle empire.veille_unites
(core.st2.IntervalTimer) -> action empire.veiller_unites (roles/stackstorm_pack/files/empire/actions/veiller_unites.sh)
qui liste `systemctl --user --failed`, les expose dans Prometheus, et ne reset-failed+restart QUE la liste d'autorisation.

Rouge sur main : ni la règle, ni l'action, ni le script n'existent. Les tests de décision exécutent le script avec un
`systemctl` bouchonné et prouvent la SÛRETÉ : seules les unités failed ET armées sont restart ; rien d'autre n'est touché.
"""
import os
import stat
import subprocess

import pytest
import yaml
from conftest import RACINE

PACK = os.path.join(RACINE, "roles/stackstorm_pack/files/empire")
SCRIPT = os.path.join(PACK, "actions/veiller_unites.sh")
ACTION = os.path.join(PACK, "actions/veiller_unites.yaml")
REGLE = os.path.join(PACK, "rules/veille_unites.yaml")


def _ecrire(chemin, contenu, mode=0o755):
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(contenu)
    os.chmod(chemin, mode)


def _systemctl_bouchon(dossier, failed, log, rc_restart=0):
    """Pose un faux `systemctl` sur le PATH : --state=failed renvoie `failed`, reset-failed/restart sont journalisés."""
    lignes = "\n".join(f"{u} loaded failed failed desc {u}" for u in failed)
    corps = (
        "#!/bin/sh\n"
        f'LOG="{log}"\n'
        'args="$*"\n'
        "case \"$args\" in\n"
        f"  *'list-units --state=failed'*) printf '%s\\n' \"{lignes}\" ;;\n"
        '  *reset-failed*) echo "$args" >> "$LOG" ;;\n'
        f'  *restart*) echo "$args" >> "$LOG" ; exit {rc_restart} ;;\n'
        "esac\n"
        "exit 0\n"
    )
    _ecrire(os.path.join(dossier, "systemctl"), corps)


def _lancer(tmp_path, liste, failed, rc_restart=0):
    bins = tmp_path / "bin"
    bins.mkdir(exist_ok=True)
    log = tmp_path / "systemctl.log"
    tf = tmp_path / "veilleur.prom"
    _systemctl_bouchon(str(bins), failed, str(log), rc_restart)
    env = dict(os.environ)
    env["PATH"] = f"{bins}:{env['PATH']}"
    env["VEILLEUR_TEXTFILE"] = str(tf)
    r = subprocess.run(
        ["/bin/sh", SCRIPT, liste],
        env=env, capture_output=True, text=True, timeout=30,
    )
    appels = log.read_text().splitlines() if log.exists() else []
    metrique = tf.read_text() if tf.exists() else ""
    return r, appels, metrique


# ---- la règle et l'action existent et sont indépendantes du cerveau ----

def test_regle_timer_independante_du_cerveau():
    r = yaml.safe_load(open(REGLE, encoding="utf-8"))
    assert r["trigger"]["type"] == "core.st2.IntervalTimer", "horloge st2 (sans Hermès), pas un geste NATS"
    assert r["action"]["ref"] == "empire.veiller_unites"
    assert r["enabled"] is True
    # liste d'autorisation vide au départ : on arme une unité à la fois, après correction racine.
    assert r["action"]["parameters"]["liste"] == ""


def test_action_remote_shell_script_protegee():
    a = yaml.safe_load(open(ACTION, encoding="utf-8"))
    assert a["runner_type"] == "remote-shell-script"
    assert a["entry_point"] == "veiller_unites.sh"
    # mêmes garde-fous immuables que remedier_unite : godadmin, clé stanley, jamais sudo.
    assert a["parameters"]["username"]["default"] == "godadmin"
    assert a["parameters"]["username"]["immutable"] is True
    assert a["parameters"]["sudo"]["default"] is False
    assert a["parameters"]["sudo"]["immutable"] is True
    assert a["parameters"]["private_key"]["default"] == "/home/stanley/.ssh/st2_vps"


def test_script_existe_et_detecte_par_failed():
    txt = open(SCRIPT, encoding="utf-8").read()
    assert "list-units --state=failed" in txt, "ne détecte QUE les unités failed (pauses = inactive/dead, jamais touchées)"


# ---- SÛRETÉ : seules les unités failed ET armées sont restart ----

def test_arme_restart_reset_avant_restart(tmp_path):
    r, appels, metrique = _lancer(tmp_path, "canari.service", ["canari.service", "autre.service"])
    assert r.returncode == 0, r.stderr
    # canari armé : reset-failed PUIS restart
    reset = [i for i, a in enumerate(appels) if "reset-failed canari.service" in a]
    restart = [i for i, a in enumerate(appels) if "restart canari.service" in a]
    assert reset and restart and reset[0] < restart[0], appels
    # autre.service NON armé : jamais restart (sûreté)
    assert not any("restart autre.service" in a for a in appels), appels
    assert not any("reset-failed autre.service" in a for a in appels), appels
    # exposé dans Prometheus, armé ou non
    assert 'empire_unite_user_echec{unite="canari.service",arme="1"} 1' in metrique
    assert 'empire_unite_user_echec{unite="autre.service",arme="0"} 1' in metrique
    assert "empire_veilleur_unites_remediees 1" in metrique
    assert "empire_veilleur_unites_hors_liste 1" in metrique


def test_liste_vide_observe_seulement(tmp_path):
    r, appels, metrique = _lancer(tmp_path, "", ["canari.service", "autre.service"])
    assert r.returncode == 0
    assert not any("restart" in a for a in appels), "liste vide = aucune remédiation"
    assert "empire_veilleur_unites_remediees 0" in metrique
    assert "empire_veilleur_unites_hors_liste 2" in metrique
    assert 'arme="0"' in metrique and 'arme="1"' not in metrique


def test_echec_restart_compte_sans_boucle(tmp_path):
    r, appels, metrique = _lancer(tmp_path, "canari.service", ["canari.service"], rc_restart=1)
    assert r.returncode == 0, "un restart raté n'écroule pas le veilleur"
    assert "empire_veilleur_unites_echecs 1" in metrique
    assert "empire_veilleur_unites_remediees 0" in metrique
    # un seul restart tenté : pas de boucle sur une cause non transitoire
    assert sum(1 for a in appels if "restart canari.service" in a) == 1, appels
