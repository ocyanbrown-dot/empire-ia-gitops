"""Issue #237 (Ocyan 19/12 03:46Z, « JE DIS OUI! » à WSL2 sur son portable) : un Ubuntu dans WSL2 devient le client
Nomad Linux du portable. Ce test dit d'avance ce que le rôle portable_windows doit poser (docs/erreurs_connues/wsl.md) :
- wsl.exe de « C:\\Program Files\\WSL » : celui de System32 répond « Access is denied » en session 0 (SSH), #9231 ;
- Ubuntu-24.04 installé sans lancement (--no-launch), configuré au premier démarrage par cloud-init (Canonical) ;
- .wslconfig : réseau miroir, CPU et mémoire plafonnés, ni la VM ni le distro arrêtés à l'inactivité (#13291) ;
- /etc/wsl.conf : systemd et un utilisateur par défaut ;
- distro démarré par une tâche planifiée de l'utilisateur, jamais SYSTEM (« Running WSL as local system is not
  supported », #9231)."""
import os
import re

import yaml

from conftest import RACINE

ROLE = os.path.join(RACINE, "roles/portable_windows")


def lire(chemin):
    return open(os.path.join(ROLE, chemin), encoding="utf-8").read()


def test_le_role_importe_les_taches_wsl():
    taches = yaml.safe_load(lire("tasks/main.yml"))
    assert any(t.get("ansible.builtin.import_tasks") == "wsl.yml" for t in taches), "tasks/wsl.yml jamais importé"


def test_wsl_exe_de_program_files_jamais_system32():
    wsl = lire("tasks/wsl.yml")
    assert "portable_wsl_exe" in wsl
    defauts = yaml.safe_load(lire("defaults/main.yml"))
    assert defauts["portable_wsl_exe"].lower() == r"c:\program files\wsl\wsl.exe"
    assert "system32\\wsl.exe" not in wsl.lower()


def test_ubuntu_installe_sans_lancement_puis_cloud_init():
    defauts = yaml.safe_load(lire("defaults/main.yml"))
    assert defauts["portable_wsl_distro"] == "Ubuntu-24.04"  # même Ubuntu que la tour et le VPS
    wsl = lire("tasks/wsl.yml")
    assert "--install" in wsl and "--no-launch" in wsl
    assert "cloud-init status --wait" in wsl
    # le fichier cloud-init porte le nom du distro (doc Canonical) et passe AVANT l'installation
    assert wsl.index(".cloud-init") < wsl.index("--install")


def test_wslconfig_miroir_plafonds_et_jamais_eteint():
    c = lire("templates/wslconfig.j2")
    sections = dict(re.findall(r"(?ms)^\[(\w+)\]\n(.*?)(?=^\[|\Z)", c))
    wsl2, general = sections.get("wsl2", ""), sections.get("general", "")
    assert re.search(r"(?m)^networkingMode=mirrored$", wsl2)
    assert re.search(r"(?m)^processors=\{\{ portable_wsl_processeurs \}\}$", wsl2)
    assert re.search(r"(?m)^memory=\{\{ portable_wsl_memoire \}\}$", wsl2)
    assert re.search(r"(?m)^vmIdleTimeout=-1$", wsl2)
    # instanceIdleTimeout vit dans [general], pas dans [wsl2] (doc wsl-config ; #13291)
    assert re.search(r"(?m)^instanceIdleTimeout=-1$", general)
    defauts = yaml.safe_load(lire("defaults/main.yml"))
    assert 1 <= int(defauts["portable_wsl_processeurs"]) < 8  # au moins un fil laissé à Windows (8 fils)


def test_cloud_init_systemd_et_utilisateur_par_defaut():
    u = lire("templates/wsl_user-data.j2")
    assert u.startswith("#cloud-config")
    donnees = yaml.safe_load(u.replace("{{ utilisateur }}", "godadmin"))
    assert any(x.get("name") == "godadmin" for x in donnees["users"] if isinstance(x, dict))
    conf = [f for f in donnees["write_files"] if f["path"] == "/etc/wsl.conf"][0]["content"]
    assert re.search(r"(?ms)^\[boot\]\s*\nsystemd=true", conf)
    assert re.search(r"(?ms)^\[user\]\s*\ndefault=godadmin", conf)


def test_distro_demarre_par_l_utilisateur_jamais_system():
    taches = yaml.safe_load(lire("tasks/wsl.yml"))
    planif = [t for t in taches if "community.windows.win_scheduled_task" in t]
    assert planif, "aucune tâche planifiée ne démarre le distro"
    p = planif[0]["community.windows.win_scheduled_task"]
    # community.windows.win_scheduled_task refuse s4u sans mot de passe (passage du 19/12 04:46Z, wsl.md ligne 13) ;
    # aucun mot de passe d'Ocyan n'est stocké : jeton de la session ouverte.
    assert p["username"] == "{{ ansible_user }}" and p["logon_type"] == "interactive_token"
    assert "logon" in {t["type"] for t in p["triggers"]}
    assert "s4u" not in lire("tasks/wsl.yml")


def test_installation_bornee_sans_store():
    taches = yaml.safe_load(lire("tasks/wsl.yml"))
    inst = [t for t in taches if "--install" in str(t.get("ansible.windows.win_command", ""))][0]
    assert "--web-download" in inst["ansible.windows.win_command"]
    assert int(inst.get("retries", 0)) <= 1 and int(inst["timeout"]) <= 900


def test_wsl_avant_prefect_dans_le_role():
    """Passage de la tour du 19/12 05:44:59Z : l'installation de Prefect par uv a échoué (dossier tenu par le worker),
    et les tâches WSL2, importées après, n'ont jamais été jouées. WSL2 ne dépend pas de Prefect : il passe avant."""
    taches = yaml.safe_load(lire("tasks/main.yml"))
    imports = [t.get("ansible.builtin.import_tasks") for t in taches if t.get("ansible.builtin.import_tasks")]
    assert imports.index("wsl.yml") < imports.index("prefect.yml")
