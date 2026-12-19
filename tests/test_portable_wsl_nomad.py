"""Issue #237, 2e étape : Ubuntu dans WSL2 devient un client Nomad Linux, appliqué par lui-même en root (gitops_racine).
Ce test dit d'avance (docs/erreurs_connues/wsl.md, lignes 3, 5 et 6) :
- réseau miroir : Windows et Ubuntu partagent les ports de 100.64.0.3 ; l'agent Windows tient 4646 et la plage
  20000-32000, le client Linux prend d'autres ports ;
- Ubuntu n'a pas d'interface tailscale0 (Tailscale reste sur Windows) : l'adresse du maillage est retenue par son
  réseau 100.64.0.0/10 ;
- pare-feu Hyper-V : un port à la fois, ouvert au maillage seulement ;
- pause sur batterie lancée par l'utilisateur, jamais SYSTEM (WSL refuse le compte système) ;
- aucun contrôleur ne joint Ubuntu par SSH (le port 22 de 100.64.0.3 est celui de Windows)."""
import os
import re

import yaml

from conftest import RACINE


def lire(chemin):
    return open(os.path.join(RACINE, chemin), encoding="utf-8").read()


def test_ubuntu_wsl_client_nomad_et_passage_root_local():
    inv = yaml.safe_load(lire("inventory/hosts.yml"))["all"]["children"]
    assert "portable_linux" in inv["nomad_clients"]["hosts"]
    assert "portable_linux" in inv["portable_wsl"]["hosts"]
    plays = yaml.safe_load(lire("site.yml"))
    racine = [p for p in plays if "gitops_racine" in (p.get("roles") or [])]
    assert racine and "portable_wsl" in racine[0]["hosts"].split(":")
    hv = yaml.safe_load(lire("host_vars/portable_linux.yml"))
    assert "ansible_connection" not in hv  # jamais « local » par défaut : un contrôleur sans --limit jouerait chez lui
    assert hv["gitops_racine_url"].startswith("https://github.com/ocyanbrown-dot/empire-ia-gitops")


def test_ports_distincts_de_l_agent_windows():
    hv = yaml.safe_load(lire("host_vars/portable_linux.yml"))
    assert hv["nomad_wsl"] is True and hv["nomad_classe"] == "calcul"
    assert hv["nomad_port_http"] != 4646
    assert hv["nomad_port_dynamique_min"] > 32000  # plage dynamique par défaut de Nomad : 20000-32000
    assert str(hv["nomad_port_http"]) in hv["nomad_adresse_locale"]
    d = yaml.safe_load(lire("roles/portable_windows/defaults/main.yml"))
    ouverts = {r["ports"] for r in d["portable_wsl_ports_entrants"]}
    assert str(hv["nomad_port_http"]) in ouverts
    assert "%d-%d" % (hv["nomad_port_dynamique_min"], hv["nomad_port_dynamique_max"]) in ouverts
    assert d["portable_wsl_nomad_adresse"] == "http://100.64.0.3:%d" % hv["nomad_port_http"]


def test_gabarit_nomad_sans_tailscale0_dans_wsl():
    t = lire("roles/nomad/templates/nomad.hcl.j2")
    wsl = t[t.index("{% if nomad_wsl | default(false) %}"):t.index("{% else %}")]
    assert 'GetAllInterfaces | include \\"network\\" \\"100.64.0.0/10\\" | attr \\"address\\"' in wsl
    assert not [l for l in wsl.splitlines() if l.startswith("bind_addr") and "tailscale0" in l]
    assert re.search(r"ports \{\s*http = \{\{ nomad_port_http \}\}", wsl)
    client = t[t.index("client {"):]
    assert "min_dynamic_port  = {{ nomad_port_dynamique_min }}" in client
    assert 'attr \\"name\\"' in client  # network_interface du client, comme sous Windows


def test_pare_feu_hyperv_port_par_port_et_pause_batterie_utilisateur():
    w = lire("roles/portable_windows/tasks/wsl.yml")
    assert "-DefaultInboundAction Allow" not in w  # jamais « tout ouvert »
    assert "New-NetFirewallHyperVRule" in w and "-RemoteAddresses 100.64.0.0/10" in w
    taches = yaml.safe_load(w)
    pause = [t for t in taches if "Batterie" in str(t.get("loop", ""))]
    assert pause, "pause du client Nomad d'Ubuntu sur batterie absente"
    p = pause[0]["community.windows.win_scheduled_task"]
    assert p["username"] == "{{ ansible_user }}" and "SYSTEM" not in str(p)
    assert "drain -self -enable" in str(pause[0]["loop"])


def test_donnees_passees_a_powershell_en_parametres_jamais_collees_dans_le_script():
    """Passage de la tour du 19/12 05:05Z : la liste des ports, collée dans le script en JSON, a cassé l'analyse de
    PowerShell (« Jeton inattendu « : » »). Classe : toute donnée Ansible entre dans PowerShell par « parameters »
    (module officiel ansible.windows.win_powershell), jamais par un filtre to_json écrit dans le script."""
    for f in ("tasks/wsl.yml", "tasks/main.yml", "tasks/prefect.yml", "tasks/reglages.yml", "tasks/bonjour.yml",
              "tasks/restauration.yml"):
        chemin = os.path.join("roles/portable_windows", f)
        if not os.path.exists(os.path.join(RACINE, chemin)):
            continue
        for t in yaml.safe_load(lire(chemin)) or []:
            ps = (t.get("ansible.windows.win_powershell") or {}).get("script", "")
            assert "to_json" not in ps and "to_nice_json" not in ps, "%s : %s" % (f, t.get("name"))
    taches = yaml.safe_load(lire("roles/portable_windows/tasks/wsl.yml"))
    pf = [t for t in taches if "Hyper-V" in t.get("name", "")][0]["ansible.windows.win_powershell"]
    assert pf["parameters"]["Regles"] == "{{ portable_wsl_ports_entrants }}"
    assert "param(" in pf["script"]


def test_regle_hyperv_deja_posee_reconnue():
    """Relevé du 19/12 06:10:19Z (etat/portable_wsl_etat.txt) : Windows rend l'adresse distante des règles Hyper-V en
    masque, jamais en /10. Comparée à « /10 », la règle était retirée puis reposée à chaque passage. La comparaison
    porte sur le réseau seulement (aucun masque écrit en dur : la barrière des adresses le prendrait pour une IP)."""
    taches = yaml.safe_load(lire("roles/portable_windows/tasks/wsl.yml"))
    script = [t for t in taches if "Hyper-V" in t.get("name", "")][0]["ansible.windows.win_powershell"]["script"]
    assert "-like '100.64.0.0/*'" in script
    assert "-eq '100.64.0.0/10'" not in script


def test_amorcage_applique_les_roles_root_une_fois_tant_que_nomad_manque():
    """Relevé du 19/12 06:29Z : minuterie gitops_racine active depuis 06:10Z, mais nomad toujours absent d'Ubuntu. Le
    passage root commence par un essai à blanc, qui ne peut pas réussir sur un Ubuntu vierge. La tour et le VPS ont eu
    leur première application pour de vrai (« sudo une dernière fois ») : Ubuntu aussi, rejouée tant que nomad manque."""
    w = lire("roles/portable_windows/tasks/wsl.yml")
    taches = yaml.safe_load(w)
    a = [t for t in taches if "première fois" in t.get("name", "")][0]["ansible.windows.win_command"]
    assert "test -x /usr/bin/nomad" in a and "--tags root" in a and "--check" not in a
    assert "historique.log" in w  # le relevé dit comment les passages root ont fini


def test_amorcage_pose_python3_debian_avant_les_depots_deb822():
    """Passage de la tour du 19/12 06:54Z, amorçage d'Ubuntu : « nomad : Dépôt apt officiel de HashiCorp » →
    « python3-debian is not installed, and install_python_debian is False ». ansible.builtin.deb822_repository (rôles
    nomad, falco, osquery) demande python3-debian, absent d'un Ubuntu de WSL vierge, présent sur la tour et le VPS."""
    taches = yaml.safe_load(lire("roles/portable_windows/tasks/wsl.yml"))
    a = [t for t in taches if "première fois" in t.get("name", "")][0]["ansible.windows.win_command"]
    apt = a[a.index("apt-get install"):]
    assert "python3-debian" in apt[:apt.index(";")]
