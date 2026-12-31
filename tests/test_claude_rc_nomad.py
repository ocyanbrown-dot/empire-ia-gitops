"""Registre 5 : Remote Control de Claude Code devient le job Nomad claude-rc, sans machine imposée (Ocyan 19/12, heure de
Toronto, 9:26 PM « il faudrait que le jeton des sessions soit sur Nomad », 9:35 PM « uniquement nomad l'aura »).

Rouge sur main : aucun job claude-rc, aucune base d'erreurs connues, la fiche 5 décrit encore claude-rc.service du VPS,
sans sonde au corps (Gatus 108). Pannes connues : docs/erreurs_connues/claude_rc.md."""
import json
import os
import re

import yaml

from conftest import RACINE

JOB = os.path.join(RACINE, "nomad/jobs/claude-rc.nomad.hcl")


def _job():
    return open(JOB, encoding="utf-8").read()


def _code():
    """Le job sans ses lignes de commentaire."""
    return "\n".join(l for l in _job().splitlines() if not l.lstrip().startswith("#"))


def test_job_lance_la_commande_officielle_sans_machine_imposee():
    j = _job()
    assert 'job "claude-rc"' in j and 'type        = "service"' in j
    assert "remote-control" in j and "--permission-mode bypassPermissions" in j
    # aucune machine nommée : seulement la capacité annoncée par la meta et le noyau
    assert '"${meta.sessions_claude}"' in j
    assert "unique.hostname" not in j
    assert not re.search(r'value\s*=\s*"(tour|vps)"', j)


def test_binaire_officiel_fige_par_somme():
    j = _job()
    assert re.search(r'claude_version = "\d+\.\d+\.\d+"', j)
    assert re.search(r'claude_sha256  = "[0-9a-f]{64}"', j)
    assert 'checksum = "sha256:${local.claude_sha256}"' in j
    assert 'DISABLE_AUTOUPDATER = "1"' in j


def test_jeton_dans_nomad_jamais_dans_git():
    j = _job()
    assert 'nomadVar "nomad/jobs/claude-rc"' in j and "uid         = 1000" in j and 'perms       = "0600"' in j
    c = _code()
    assert "CLAUDE_CODE_OAUTH_TOKEN" not in c and "ANTHROPIC_API_KEY" not in c
    # le jeton rafraîchi revient à la variable par l'API des tâches (identité de charge)
    assert 'unix://$NOMAD_SECRETS_DIR/api.sock' in j and "nomad var put" in j
    for interdit in ("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "CLAUDE_CODE_DISABLE_FEATURE_FLAGS", "DISABLE_GROWTHBOOK"):
        assert interdit not in c


def test_confiance_et_route_naturelle_otee_du_seul_processus_claude():
    j = _job()
    assert 'D="$(readlink -f "$HOME/sessions")"' in j and "hasTrustDialogAccepted" in j and "remoteDialogSeen" in j
    assert "exec env -u ANTHROPIC_BASE_URL -u ANTHROPIC_AUTH_TOKEN" in j


def test_meta_sessions_claude_posee_depuis_host_vars():
    plays = yaml.safe_load(open(os.path.join(RACINE, "site.yml"), encoding="utf-8"))
    play = [p for p in plays if p.get("name", "").startswith("Jobs Nomad")][0]
    meta = [t for t in play["tasks"] if t.get("name", "").startswith("Meta lue")][0]
    assert "sessions_claude" in meta["ansible.builtin.shell"]
    for h in ("tour",):
        hv = yaml.safe_load(open(os.path.join(RACINE, "host_vars", h + ".yml"), encoding="utf-8"))
        assert hv.get("sessions_claude") == "oui", h


def test_fiche_5_sonde_au_corps_et_job_nomad():
    fiches = {m["numero"]: m for m in json.load(open(os.path.join(RACINE, "docs/SLO_MODULES.json"), encoding="utf-8"))["modules"]}
    f = fiches[5]
    assert "Nomad" in f["module"] and "claude-rc.service" not in f["module"]
    assert f["sonde_sante"] == "claude-rc-connecte"
    assert f["preuve"]["demarre"] == {"nomad": "claude-rc", "groupe": "rc"}
    gatus = open(os.path.join(RACINE, "roles/gatus_preuves/templates/56-modules.yaml.j2"), encoding="utf-8").read()
    bloc = gatus.split("name: claude-rc-connecte", 1)[1].split("\n  - ", 1)[0]
    assert "[BODY].Items.connecte == true" in bloc and "/v1/var/nomad/jobs/claude-rc/etat" in bloc


def test_base_erreurs_connues():
    assert os.path.isfile(os.path.join(RACINE, "docs/erreurs_connues/claude_rc.md"))


def _canari():
    canari = open(os.path.join(RACINE, "nomad/jobs/canari-claude-rc.nomad.hcl"), encoding="utf-8").read()
    return "\n".join(l for l in canari.splitlines() if not l.lstrip().startswith("#"))


def test_canari_ne_recopie_pas_l_hote():
    """#821 : en pilote exec, le chroot recopiait environ 14 Go sur le portable WSL2 à chaque passage. Rouge sur main
    (exec), vert sur la tête (docker, image officielle figée). busybox : ni bash, ni python3, ni date -d avec fuseau."""
    c = _canari()
    assert re.search(r'(?m)^\s*driver\s*=\s*"docker"', c) and 'driver = "exec"' not in c
    assert re.search(r'image\s*=\s*"hashicorp/nomad:[0-9.]+@sha256:[0-9a-f]{64}"', c)
    for absent in ("bash", "python3", "date -d"):
        assert absent not in c
    assert "ModifyTime" in c


def test_pilote_exec_limites_dures():
    """Mémoire dure (memory.max = memory, sans memory_max) et ephemeral_disk pour claude-rc (exec) et son canari
    (docker depuis #821). CPU : Ocyan 31/12 « claude-rc prend trop de jus pour rien » — la tâche principale passe du
    cœur dédié (cores=1, ~3600 MHz réservés, pic 3 j ~895) à une part réservée cpu=1800 (la plus récente remplace le
    choix du 19/12, [D-37]) ; exec n'a pas de cpu_hard_limit, donc elle déborde quand le CPU est libre. Le canari, lui,
    garde son cœur dédié (cores=1)."""
    for texte, pilote in ((_code(), "exec"), (_canari(), "docker")):
        assert "raw_exec" not in texte
        assert re.search(r'(?m)^\s*driver\s*=\s*"%s"' % pilote, texte)
        assert "memory_max" not in texte
        assert re.search(r"(?ms)ephemeral_disk\s*\{\s*size\s*=\s*\d+", texte)
    # claude-rc (exec) : part CPU réservée, plus de cœur dédié (right-size 31/12).
    assert re.search(r"(?m)^\s*cpu\s*=\s*1800\s*$", _code())
    assert not re.search(r"(?m)^\s*cores\s*=", _code())
    # Le canari (docker) garde sa limite CPU dure par cœur réservé.
    assert re.search(r"(?m)^\s*cores\s*=\s*1\s*$", _canari())
    j = _code()
    assert j.count('type      = "host"') == 2 and j.count("volume_mount") == 6
    assert j.count('pid_mode = "host"') == 2
    assert "--capacity 6" in j
    # exec lance en gid 0 : retour en godadmin:godadmin avant tout fichier écrit.
    assert "sudo -n -H -u godadmin -g godadmin" in j
    erreurs = open(os.path.join(RACINE, "docs/erreurs_connues/nomad.md"), encoding="utf-8").read()
    ligne = [l for l in erreurs.splitlines() if "raw_exec : aucune limite CPU dure" in l][0]
    assert "claude-rc" not in ligne


def test_volumes_hote_la_ou_les_sessions_vont():
    g = open(os.path.join(RACINE, "roles/nomad/templates/nomad.hcl.j2"), encoding="utf-8").read()
    bloc = g.split("sessions_claude | default('')) == 'oui' %}", 1)[1].split("{% endif %}", 1)[0]
    assert 'host_volume "godadmin"' in bloc and 'path      = "/home/godadmin"' in bloc
    assert 'host_volume "opt"' in bloc and 'path      = "/opt"' in bloc


def test_tmpdir_vrai_dossier_nfs_pas_un_lien():
    """26/12 1:04 PM ET : Claude Code 2.1.337 refuse un dossier temporaire qui est un lien symbolique et sort en
    code 0 (le job meurt sans que Nomad le relance). Le dossier temporaire passe par CLAUDE_CODE_TMPDIR, un vrai
    dossier sous ~/travail (NFSv4, 0700, partagé par le répartiteur #661), créé par install -d ; le lien
    /tmp/claude-<uid> n'est plus posé comme dossier temporaire. Rouge sur main (le lien), vert sur la tête.
    Pannes connues : docs/erreurs_connues/claude_rc.md (26/12)."""
    c = _code()
    assert 'CLAUDE_CODE_TMPDIR="$HOME/travail/claude-tmp"' in c
    assert 'install -d -m 0700 "$HOME/travail/claude-tmp"' in c
    # plus aucun lien symbolique posé comme dossier temporaire des sessions (la cause refusée par Claude Code)
    assert 'ln -s "$HOME/.cache/claude-tmp" "/tmp/claude-$(id -u)"' not in c
