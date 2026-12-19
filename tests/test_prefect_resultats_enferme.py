"""Stockage partagé des résultats de Prefect : la clé n'ouvre plus les fichiers de godadmin (19/12, cloisonnement).

Avant : la clé était autorisée dans ~godadmin/.ssh/authorized_keys avec « sftp-server -d <dossier> » ; -d ne fait que
changer le dossier de départ, sans enfermer : la clé lisait et écrivait tous les fichiers de godadmin.
Après : un compte système dédié (prefect-resultats, sans shell ni mot de passe), enfermé par sshd lui-même (fonctions
officielles d'OpenSSH : Match User, ChrootDirectory, ForceCommand internal-sftp), posé par le passage root de la tour
(rôle gitops_racine, --tags root) ; la clé n'est autorisée que pour ce compte, et retirée de godadmin.
"""
import json
import os
import re
import shutil
import subprocess

import jinja2
import pytest
import yaml

from conftest import RACINE

JOB = "nomad/jobs/prefect-worker.nomad.hcl"
FLUX = "roles/prefect_worker/files/fuites_depot.py"
MAIN = "roles/prefect_worker/tasks/main.yml"
RACINE_TACHES = "roles/prefect_worker/tasks/resultats_racine.yml"
GABARIT = "roles/prefect_worker/templates/sshd_prefect_resultats.conf.j2"
DEFAUTS = "roles/prefect_worker/defaults/main.yml"


def _texte(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def _yaml(chemin):
    return yaml.safe_load(_texte(chemin))


def _defauts():
    d = _yaml(DEFAUTS)
    d["prefect_resultats_dossier_sftp"] = "/" + d["prefect_resultats_sous_dossier"]
    return d


def _toutes_taches(taches):
    for t in taches or []:
        yield t
        for cle in ("block", "rescue", "always"):
            yield from _toutes_taches(t.get(cle))


def _module(t, nom):
    return t.get("ansible.builtin." + nom)


def _gabarit_rendu():
    d = _defauts()
    return jinja2.Template(_texte(GABARIT)).render(ansible_managed="géré par Ansible", **d)


def test_cle_plus_autorisee_pour_godadmin():
    """Aucun rôle n'écrit la clé du stockage dans un authorized_keys d'utilisateur ; la ligne de godadmin est retirée."""
    for racine, _, fichiers in os.walk(os.path.join(RACINE, "roles")):
        for f in fichiers:
            texte = open(os.path.join(racine, f), encoding="utf-8", errors="replace").read()
            if not f.endswith((".yml", ".yaml")) or "prefect_resultats" not in texte:
                continue
            donnees = yaml.safe_load(texte)
            for t in _toutes_taches(donnees if isinstance(donnees, list) else []):
                m = _module(t, "lineinfile") or _module(t, "blockinfile") or _module(t, "copy") or {}
                if "authorized_keys" in str(m.get("path", "")) + str(m.get("dest", "")):
                    assert m.get("state") == "absent", (f, t.get("name"))
    taches = _yaml(MAIN)
    retrait = [t for t in taches if (_module(t, "lineinfile") or {}).get("path", "").endswith("/.ssh/authorized_keys")]
    assert len(retrait) == 1
    li = _module(retrait[0], "lineinfile")
    assert li["state"] == "absent" and li["regexp"] == " {{ prefect_resultats_cle_nom }}$"
    assert "{{ ansible_facts.env.HOME }}" in li["path"]
    # Plus de commande forcée sftp-server -d (qui n'enfermait pas) nulle part dans le rôle.
    assert "sftp-server" not in json.dumps(taches) and "prefect_resultats_sftp_server" not in _texte(DEFAUTS)


def test_bloc_match_enferme_le_compte():
    lignes = [l.strip() for l in _gabarit_rendu().splitlines() if l.strip() and not l.strip().startswith("#")]
    d = _defauts()
    assert lignes[0] == "Match User %s" % d["prefect_resultats_compte"]
    reglages = dict(l.split(None, 1) for l in lignes[1:])
    assert reglages["ChrootDirectory"] == d["prefect_resultats_chroot"]
    assert reglages["ForceCommand"] == "internal-sftp"
    for cle in ("AllowTcpForwarding", "X11Forwarding", "PermitTTY", "PermitTunnel", "AllowAgentForwarding",
                "AllowStreamLocalForwarding", "PasswordAuthentication", "KbdInteractiveAuthentication"):
        assert reglages[cle] == "no", cle
    assert reglages["AuthenticationMethods"] == "publickey"
    assert reglages["AuthorizedKeysFile"] == d["prefect_resultats_cles_autorisees"] + "/%u"
    # Enfermement hors du profil de godadmin, clés autorisées hors de l'enfermement et à root.
    assert not d["prefect_resultats_chroot"].startswith("/home/")
    assert d["prefect_resultats_cles_autorisees"].startswith("/etc/ssh/")
    assert d["prefect_resultats_sshd_conf"].startswith("/etc/ssh/sshd_config.d/")
    assert d["prefect_resultats_sshd_conf"].endswith(".conf")  # seul motif lu par l'Include d'Ubuntu


def test_taches_root_et_joues_par_le_passage_root():
    """Compte, enfermement et sshd : importés avec l'étiquette root (passage root seulement, sauté par --skip-tags root)."""
    taches = _yaml(MAIN)
    imp = [t for t in taches if t.get("ansible.builtin.import_tasks") == "resultats_racine.yml"]
    assert len(imp) == 1 and imp[0]["tags"] == ["root"]
    # Tour seulement (le passage root joue aussi le VPS) : chaque tâche de premier niveau, bloc compris, le dit.
    for t in _yaml(RACINE_TACHES):
        assert "inventory_hostname == 'tour'" in json.dumps(t.get("when", "")), t.get("name")
    racine = list(_toutes_taches(_yaml(RACINE_TACHES)))
    d = _defauts()
    compte = [_module(t, "user") for t in racine if _module(t, "user")]
    assert len(compte) == 1
    c = compte[0]
    assert c["name"] == "{{ prefect_resultats_compte }}" and c["system"] is True
    assert c["shell"] == "/usr/sbin/nologin" and c["password"] == "*" and c["create_home"] is False
    dossiers = {(_module(t, "file") or {}).get("path"): _module(t, "file") for t in racine if _module(t, "file")}
    chroot = dossiers["{{ prefect_resultats_chroot }}"]
    assert (chroot["owner"], chroot["group"], chroot["mode"]) == ("root", "root", "0755")
    ecrit = dossiers["{{ prefect_resultats_chroot }}/{{ prefect_resultats_sous_dossier }}"]
    assert ecrit["owner"] == "{{ prefect_resultats_compte }}" and ecrit["mode"] == "0700"
    cles = dossiers["{{ prefect_resultats_cles_autorisees }}"]
    assert (cles["owner"], cles["mode"]) == ("root", "0755")
    autorisee = [_module(t, "copy") for t in racine if (_module(t, "copy") or {}).get("content")][0]
    assert autorisee["dest"] == "{{ prefect_resultats_cles_autorisees }}/{{ prefect_resultats_compte }}"
    assert autorisee["owner"] == "root" and autorisee["mode"] == "0644"
    assert autorisee["content"].startswith('restrict,from="{{ prefect_resultats_depuis }}" ')
    assert d["prefect_resultats_cle_pub"].startswith("/home/{{ utilisateur }}/")  # le passage root a HOME=/root
    # sshd : bloc essayé seul avant d'être posé, configuration entière essayée ensuite, retour arrière sinon,
    # relecture sans arrêt, preuve par sshd -T.
    bloc = [t for t in _yaml(RACINE_TACHES) if "block" in t][0]
    gab = _module(bloc["block"][0], "template")
    assert gab["dest"] == "{{ prefect_resultats_sshd_conf }}" and gab["validate"] == "/usr/sbin/sshd -t -f %s"
    assert gab["backup"] is True
    assert _module(bloc["block"][1], "command")["argv"] == ["/usr/sbin/sshd", "-t"]
    assert any(_module(t, "fail") for t in bloc["rescue"])
    rel = [_module(t, "command") for t in racine if (_module(t, "command") or {}).get("argv", [""])[0] == "systemctl"]
    assert rel and rel[0]["argv"] == ["systemctl", "try-reload-or-restart", "ssh.service"]
    eff = [t for t in racine if "-T" in (_module(t, "command") or {}).get("argv", [])]
    assert eff and "user={{ prefect_resultats_compte }}" in eff[0]["ansible.builtin.command"]["argv"][3]
    # Le rôle prefect_worker est joué sur la tour par un play de site.yml : --tags root --limit tour l'atteint.
    site = _yaml("site.yml")
    assert any(p.get("hosts") == "tour" and any(isinstance(r, dict) and r.get("role") == "prefect_worker"
                                                for r in p.get("roles") or []) for p in site)


def test_workers_pointent_vers_le_compte_enferme(charger):
    job = _texte(JOB)
    groupes = re.split(r'(?m)^  group "([^"]+)" \{', job)
    g = {groupes[i]: groupes[i + 1] for i in range(1, len(groupes), 2)}
    assert set(g) == {"linux", "conteneur", "vps", "windows"}
    for nom, texte in g.items():
        assert re.search(r'EMPIRE_RESULTATS_UTILISATEUR\s*=\s*"prefect-resultats"', texte), nom
        assert re.search(r'EMPIRE_RESULTATS_DOSSIER\s*=\s*"/resultats"', texte), nom
    assert "godadmin" not in re.findall(r'EMPIRE_RESULTATS_\w+\s*=\s*"([^"]*)"', job)
    m = charger(FLUX)
    assert m.RESULTATS_UTILISATEUR == "prefect-resultats" and m.RESULTATS_DOSSIER == "/resultats"
    d = _defauts()
    assert d["prefect_resultats_compte"] == m.RESULTATS_UTILISATEUR
    assert d["prefect_resultats_dossier_sftp"] == m.RESULTATS_DOSSIER


@pytest.mark.skipif(not shutil.which("sshd") and not os.path.exists("/usr/sbin/sshd"), reason="OpenSSH absent")
def test_sshd_lit_le_bloc_et_ne_le_laisse_pas_deborder(tmp_path):
    """OpenSSH lui-même : le bloc est accepté, s'applique au compte enfermé, et ne déborde pas sur les autres comptes
    (le bloc Match d'un fichier inclus finit avec le fichier), même avec l'Include en tête comme sur Ubuntu."""
    sshd = shutil.which("sshd") or "/usr/sbin/sshd"
    cle_hote = tmp_path / "hote"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(cle_hote)], check=True)
    inclus = tmp_path / "inclus"
    inclus.mkdir()
    (inclus / "10-prefect-resultats.conf").write_text(_gabarit_rendu(), encoding="utf-8")
    conf = tmp_path / "sshd_config"
    conf.write_text("Include %s/*.conf\nHostKey %s\nX11Forwarding yes\nAllowTcpForwarding yes\n"
                    "PermitTTY yes\n" % (inclus, cle_hote), encoding="utf-8")
    seul = subprocess.run([sshd, "-t", "-f", str(inclus / "10-prefect-resultats.conf"), "-h", str(cle_hote)],
                          capture_output=True, text=True)
    if "privilege separation" in seul.stderr.lower():
        pytest.skip("sshd demande /run/sshd : " + seul.stderr.strip()[:120])
    assert seul.returncode == 0, seul.stderr

    def effectif(compte):
        r = subprocess.run([sshd, "-T", "-f", str(conf), "-C", "user=%s,host=tour,addr=100.64.0.2" % compte],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return set(r.stdout.splitlines())

    d = _defauts()
    e = effectif("prefect-resultats")
    for ligne in ("chrootdirectory " + d["prefect_resultats_chroot"], "forcecommand internal-sftp",
                  "allowtcpforwarding no", "x11forwarding no", "permittty no", "permittunnel no",
                  "allowagentforwarding no", "authorizedkeysfile %s/%%u" % d["prefect_resultats_cles_autorisees"]):
        assert ligne in e, ligne
    autre = effectif("godadmin")
    assert "x11forwarding yes" in autre and "allowtcpforwarding yes" in autre and "permittty yes" in autre
    assert "chrootdirectory none" in autre and "forcecommand none" in autre
