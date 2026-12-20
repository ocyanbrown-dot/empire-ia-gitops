"""Répartiteur Nomad des sessions, route dorée (module 589, issue #661). Rouge sur main : rôle, jobs et fiche absents."""
import importlib.util
import json
import os

import yaml

from conftest import RACINE

F = os.path.join(RACINE, "roles/repartiteur/files")


def _module(nom, fichier):
    spec = importlib.util.spec_from_file_location(nom, os.path.join(F, fichier))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _lire(chemin):
    return open(os.path.join(RACINE, chemin), encoding="utf-8").read()


def test_hook_rend_updated_input_complet_sans_decision():
    r = _module("route_nomad", "route_nomad.py")
    entree = {"tool_name": "Bash", "tool_input": {"command": "ls -la", "description": "liste", "timeout": 5000}}
    sortie = r.hook(entree)["hookSpecificOutput"]
    assert sortie["hookEventName"] == "PreToolUse" and "permissionDecision" not in sortie
    u = sortie["updatedInput"]
    assert u["description"] == "liste" and u["timeout"] == 5000
    assert "route-nomad lance" in u["command"].split("\n", 1)[0] and "\nls -la\n" in u["command"]
    # idempotent, autre outil ignoré
    assert r.hook({"tool_name": "Bash", "tool_input": {"command": u["command"]}}) is None
    assert r.hook({"tool_name": "Read", "tool_input": {"file_path": "/x"}}) is None


def test_secrets_exclus_et_script_aller_retour():
    r = _module("route_nomad", "route_nomad.py")
    env = r.environnement({"HOME": "/home/godadmin", "GH_TOKEN": "x", "API_KEY": "y", "NOMAD_ALLOC_ID": "z", "LANG": "C"})
    assert env == {"HOME": "/home/godadmin", "LANG": "C"}
    s = r.script("echo 'a b'", "/tmp", env)
    assert "export LANG='C'" in s and "cd '/tmp'" in s and "eval 'echo '\\''a b'\\'''" in s
    assert r.charge(s) and len(r.charge(s)) < r.CHARGE_MAX


def test_poser_hook_fusionne_et_idempotent(tmp_path):
    p = _module("poser_hook", "poser_hook.py")
    f = tmp_path / "settings.json"
    f.write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
    assert p.main(str(f), "/home/godadmin/.local/bin/route-nomad hook") == 0
    d = json.loads(f.read_text())
    assert d["permissions"] == {"defaultMode": "bypassPermissions"}
    assert d["hooks"]["PreToolUse"] == [{"matcher": "Bash", "hooks": [
        {"type": "command", "command": "/home/godadmin/.local/bin/route-nomad hook"}]}]
    assert p.poser(d, "/home/godadmin/.local/bin/route-nomad hook")[1] is False


def test_jamais_le_vps_et_portable4_prevu():
    inv = yaml.safe_load(_lire("inventory/hosts.yml"))["all"]["children"]
    clients = inv["repartiteur_clients"]["hosts"]
    assert "vps" not in clients
    assert {"empire-ia-portable1", "empire-ia-portable2", "empire-ia-portable3", "portable_linux",
            "empire-ia-portable4"} <= set(clients)
    assert "maillage_ip" not in yaml.safe_load(_lire("host_vars/empire-ia-portable4.yml"))
    assert "vps" in yaml.safe_load(_lire("roles/repartiteur/defaults/main.yml"))["repartiteur_interdits"]
    serveur = _lire("roles/repartiteur/tasks/nfs_serveur.yml")
    assert "reject('equalto', hostvars['vps']['maillage_ip']" in serveur and "vers3, v: \"n\"" in serveur
    assert "end_host" in _lire("roles/repartiteur/tasks/nfs_client.yml")


def test_play_et_hook_poses_par_le_role():
    plays = yaml.safe_load(_lire("site.yml"))
    p = [x for x in plays if "repartiteur" in (x.get("roles") or [])]
    assert len(p) == 1 and p[0]["tags"] == ["repartiteur"] and "!vps" in p[0]["hosts"]
    assert p[0]["ignore_unreachable"] is True
    sessions = _lire("roles/repartiteur/tasks/sessions.yml")
    assert "poser_hook.py" in sessions and "' hook'" in sessions


def test_jobs_memes_fichiers_partout():
    job = _lire("nomad/jobs/session-commande.nomad.hcl")
    assert 'operator  = "set_contains"' in job and "mount --bind /srv/route-nomad/$o/travail /home/godadmin/travail" in job
    assert "mount --bind /home/godadmin/.cache/claude-tmp /tmp/claude-1000" in job
    assert 'ln -s "$HOME/.cache/claude-tmp" "/tmp/claude-$(id -u)"' in _lire("nomad/jobs/claude-rc.nomad.hcl")


def test_fiche_589_et_sonde_au_corps():
    m = {x["numero"]: x for x in json.loads(_lire("docs/SLO_MODULES.json"))["modules"]}[589]
    assert m["cle_sonde"] == "repartiteur-route-doree" and m["preuve"]["travail"]["sloth"] == [
        ["repartiteur", "repartiteur-commandes-par-nomad"]]
    gatus = _lire("roles/gatus_preuves/templates/56-modules.yaml.j2")
    assert "name: repartiteur-route-doree" in gatus and "empire_repartiteur_processus_hors_nomad) == bool 0" in gatus
    assert "FOCUS point 3" in _lire("changements.d/repartiteur-sessions.md")
    assert "| 589 |" in _lire("docs/REGISTRE_MODULES.md")


def test_outils_poses_et_contraints_verrou_par_depot():
    job = _lire("nomad/jobs/session-commande.nomad.hcl")
    assert '"${meta.outils_sessions}"' in job
    outils = _lire("roles/repartiteur/tasks/outils.yml")
    assert "--require-hashes" in outils and "repartiteur_meta_cle: outils_sessions" in outils
    assert "repartiteur_outils.rc == 0" in outils
    r = _module("route_nomad", "route_nomad.py")
    assert "flock -w 600 9" in r.script("true", "/tmp", {})
    assert 'claude_version = "2.1.353"' in _lire("nomad/jobs/claude-rc.nomad.hcl")


def test_vps_et_hors_travail_restent_sur_l_origine():
    """Ocyan 20/12 2:45 AM ET : pas d'accès au VPS depuis les portables ; hors de ~/travail, rien n'est partagé."""
    r = _module("route_nomad", "route_nomad.py")
    t = "/home/godadmin/travail"
    for c in ("ssh vps 'cd ~/duet && ls'", "gh pr merge 662 --squash", "git push -u origin b", "git -C x fetch origin",
              "rsync -a a vps:/tmp/", "scp f 10.77.0.1:/tmp", "cat ~/.ssh/config"):
        assert r.job_pour(c, t, t) == r.JOB_ORIGINE, c
    for c in ("pytest -q", "git status && git log -3", "git commit -m 'fix gh'", "echo high five"):
        assert r.job_pour(c, t + "/sessions", t) == r.JOB, c
    assert r.job_pour("ls", "/home/godadmin/wt-alertes", t) == r.JOB_ORIGINE
    assert '"$HOME/travail/.verrous' in r.script("true", "/tmp", {})


def test_variante_origine_ne_differe_que_par_id_et_contrainte():
    general = _lire("nomad/jobs/session-commande.nomad.hcl")
    origine = _lire("nomad/jobs/session-commande-origine.nomad.hcl")
    bloc = """  # Ocyan 20/12 2:45 AM ET : les commandes qui parlent au VPS"""
    assert bloc in origine and '"${attr.unique.hostname}"' in origine
    corps = origine.split("\n", 3)[3]  # sans l'en-tête de 3 lignes
    debut = corps.index(bloc)
    fin = corps.index("  group \"commande\" {")
    corps = (corps[:debut] + corps[fin:]).replace("${var.origine}-origine", "${var.origine}")
    assert corps == general


def test_seul_travail_exporte_et_ssh_jamais_partage():
    d = yaml.safe_load(_lire("roles/repartiteur/defaults/main.yml"))
    assert d["repartiteur_exports"] == [{"source": "{{ repartiteur_travail }}", "nom": "travail"}]
    assert d["repartiteur_travail"] == "/home/godadmin/travail"
    assert not any(".ssh" in x or x in ("", ".") for x in d["repartiteur_travail_deplaces"])
    assert {"sessions", "empire-ia-gitops", ".cache/claude-tmp"} <= set(d["repartiteur_travail_deplaces"])
    serveur = _lire("roles/repartiteur/tasks/nfs_serveur.yml")
    assert "(rw,sync,subtree_check," in serveur and "no_subtree_check" not in serveur
    client = _lire("roles/repartiteur/tasks/nfs_client.yml")
    assert "/maison\"\n    state: absent" in client and "travail/sessions/." in client
