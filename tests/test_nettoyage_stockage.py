"""Ocyan 19/12 16:01Z : « Faire un gros clean up de tout les stockage de tout les appareils ça serait bien » ; sur le
portable : « En autant que docker ne prennent pas toute la place de mon stockage de portable ». Rôle nettoyage_stockage :
réglages officiels qui bornent les caches purs (journald, apt, builder.gc et rotation des journaux de Docker, daemon.json
fusionné), inventaire en lecture seule par machine (etat/nettoyage_<machine>.txt) ; RIEN n'est retiré, ce qui n'est pas
un cache est listé pour la décision d'Ocyan. Rouge sur main (le rôle n'existe pas)."""
import json
import os
import re

import pytest
import yaml

from conftest import RACINE

ROLE = os.path.join(RACINE, "roles/nettoyage_stockage")


def _yaml(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def _toutes(taches):
    for t in taches or []:
        yield t
        for cle in ("block", "rescue", "always"):
            yield from _toutes(t.get(cle))


def _taches_du_role():
    out = []
    for nom in sorted(os.listdir(os.path.join(ROLE, "tasks"))):
        out += [(nom, t) for t in _toutes(_yaml("roles/nettoyage_stockage/tasks/" + nom))]
    return out


def test_play_root_sur_les_trois_linux_apres_gitops_racine_et_avant_la_bascule_de_docker():
    plays = _yaml("site.yml")
    noms = [p.get("name") or "" for p in plays]
    jeu = [p for p in plays if "nettoyage_stockage" in str(p.get("roles"))]
    assert len(jeu) == 1
    assert jeu[0]["hosts"] == "vps:tour:portable_wsl"
    assert "root" in jeu[0]["tags"] and "nettoyage" in jeu[0]["tags"]
    i = noms.index(jeu[0]["name"])
    racine = [k for k, n in enumerate(noms) if n.startswith("Réconciliation root")][0]
    bascule = [k for k, p in enumerate(plays) if "docker_data_root" in str(p.get("roles"))][0]
    assert racine < i < bascule, "après gitops_racine ; avant docker_data_root, dont la copie de daemon.json garde ces réglages"


def test_un_echec_ne_retire_la_machine_d_aucun_play_root_et_l_inventaire_est_toujours_ecrit():
    main = _yaml("roles/nettoyage_stockage/tasks/main.yml")
    assert len(main) == 1 and {"block", "rescue", "always"} <= set(main[0])
    toujours = str(main[0]["always"])
    assert "releve.yml" in toujours and "nettoyage.txt.j2" in toujours
    assert "releve.yml" not in str(main[0]["block"])


def test_rien_n_est_retire_par_le_role():
    """Ni fichier retiré, ni commande de retrait lancée : les commandes officielles ne sont que du texte de l'inventaire."""
    for nom, t in _taches_du_role():
        f = t.get("ansible.builtin.file") or {}
        assert f.get("state") != "absent", (nom, t.get("name"))
        assert not any(k.startswith("community.docker") for k in t), (nom, t.get("name"))
        argv = (t.get("ansible.builtin.command") or {}).get("argv") or []
        assert not set(argv) & {"rm", "prune", "purge", "clean", "autoclean", "--vacuum-size", "remove"}, (nom, argv)
        sh = (t.get("ansible.builtin.shell") or {}).get("cmd", "")
        for l in sh.splitlines():
            l = l.strip()
            # Une commande de retrait n'apparaît qu'en texte (4e champ d'une ligne o "…" "…" "…" "…" de l'inventaire).
            if re.search(r"(apt-get clean|vacuum|cache purge|cache clean|builder prune|image rm|volume rm|snap remove)", l):
                assert re.search(r'"[^"]*(apt-get clean|vacuum|cache purge|cache clean|snap remove)[^"]*"', l), (nom, l)
    releve = list(_toutes(_yaml("roles/nettoyage_stockage/tasks/releve.yml")))
    for t in releve:
        if "ansible.builtin.shell" in t:
            assert t.get("check_mode") is False and t.get("changed_when") is False, t["name"]


def test_daemon_json_fusionne_existant_garde_valide_par_dockerd_et_sauve():
    texte = _lire("roles/nettoyage_stockage/tasks/docker.yml")
    assert "combine(existant, recursive=true)" in texte, "l'existant l'emporte : rien d'écrasé"
    taches = list(_toutes(_yaml("roles/nettoyage_stockage/tasks/docker.yml")))
    pose = [t for t in taches if (t.get("ansible.builtin.copy") or {}).get("dest") == "{{ nettoyage_docker_json }}"][0]
    assert pose["ansible.builtin.copy"]["validate"] == "dockerd --validate --config-file %s"
    assert pose["ansible.builtin.copy"]["backup"] is True
    d = _yaml("roles/nettoyage_stockage/defaults/main.yml")
    assert d["nettoyage_docker_json"] == "/etc/docker/daemon.json"
    ddr = _yaml("roles/docker_data_root/defaults/main.yml")
    assert d["nettoyage_docker_bascule"] == ddr["docker_data_root_etat"] + "/arret_en_cours"
    assert ddr["docker_data_root_daemon_json"] == d["nettoyage_docker_json"]
    bloc = [t for t in taches if "block" in t][0]
    assert "not nettoyage_bascule.stat.exists" in bloc["when"]
    # Rotation des journaux seulement pour les pilotes qui la comprennent (moby #53990, #54483).
    assert d["nettoyage_docker_pilotes_rotation"] == ["json-file", "local"]
    assert "max-count" not in str(d["nettoyage_docker_journaux"])
    assert "data-root" not in texte.replace("data-root posé", "")


def test_docker_redemarre_seulement_sans_aucun_conteneur_en_marche():
    taches = list(_toutes(_yaml("roles/nettoyage_stockage/tasks/docker.yml")))
    r = [t for t in taches if (t.get("ansible.builtin.systemd_service") or {}).get("state") == "restarted"]
    assert len(r) == 1
    quand = " ".join(r[0]["when"])
    assert "nettoyage_conteneurs.stdout | trim | length == 0" in quand
    assert "not ansible_check_mode" in quand and "nettoyage_json_pose is changed" in quand


def test_reglages_officiels_journald_et_apt_valides_par_leurs_outils():
    d = _yaml("roles/nettoyage_stockage/defaults/main.yml")
    assert d["nettoyage_journald_dropin"].startswith("/etc/systemd/journald.conf.d/")
    assert d["nettoyage_journald_max_defaut"] == "1G" and d["nettoyage_journald_max"]["portable_linux"] == "500M"
    assert d["nettoyage_builder_garde"] == {"vps": "2GB", "tour": "5GB", "portable_linux": "5GB"}
    texte = _lire("roles/nettoyage_stockage/tasks/reglages.yml")
    assert "SystemMaxUse=" in texte and 'APT::Periodic::AutocleanInterval "{{ nettoyage_apt_autoclean_jours }}";' in texte
    assert "validate: apt-config -c %s dump" in texte
    assert "systemd-journald" in _lire("roles/nettoyage_stockage/handlers/main.yml")


def test_wsl_sparse_laisse_eteint_avec_sa_raison_et_wslconfig_pas_touche():
    d = _yaml("roles/nettoyage_stockage/defaults/main.yml")
    assert d["nettoyage_wsl_sparse"] is False
    defauts = _lire("roles/nettoyage_stockage/defaults/main.yml")
    for issue in ("#13075", "#41837", "#42179"):
        assert issue in defauts
    # Changer .wslconfig arrête la VM de WSL2 (wsl --shutdown) : rien n'y est ajouté.
    assert "sparse" not in _lire("roles/portable_windows/templates/wslconfig.j2").lower()
    assert "| 16 |" in _lire("docs/erreurs_connues/wsl.md")


def test_inventaires_recopies_sur_le_vps():
    eau = _lire("roles/eau_top/tasks/main.yml")
    assert "/var/lib/empire-ia/nettoyage_{{ inventory_hostname }}.txt" in eau
    assert "etat/nettoyage_{{ inventory_hostname }}.txt" in eau
    principal = _yaml("roles/portable_windows/tasks/main.yml")
    assert any(t.get("ansible.builtin.import_tasks") == "nettoyage.yml" for t in principal)
    n = _yaml("roles/portable_windows/tasks/nettoyage.yml")
    lectures = [t for t in n if "ansible.windows.win_powershell" in t]
    assert len(lectures) == 2
    for t in lectures:
        assert t["check_mode"] is False and "$Ansible.Changed = $false" in t["ansible.windows.win_powershell"]["script"]
        assert not re.search(r"Remove-Item|Clear-RecycleBin|cleanmgr\.exe|StartComponentCleanup\s*$|compact vdisk\s*$",
                             t["ansible.windows.win_powershell"]["script"].replace("'", ""), re.M)
    pd = _yaml("roles/portable_windows/defaults/main.yml")
    assert pd["portable_nettoyage_etat"].endswith("/etat/nettoyage_portable.txt")
    assert pd["portable_nettoyage_etat_wsl"].endswith("/etat/nettoyage_portable_linux.txt")
    assert pd["portable_nettoyage_wsl_fichier"] == "/var/lib/empire-ia/nettoyage_portable_linux.txt"


def test_pannes_connues_et_molecule():
    kedb = _lire("docs/erreurs_connues/nettoyage_stockage.md")
    assert len(re.findall(r"(?m)^\| \d+ \|", kedb)) >= 12
    for issue in ("#54122", "#46864", "#53990", "#37559", "#40210", "#13075", "#41837"):
        assert issue in kedb
    lots = json.loads(_lire("molecule/default/lots.json"))["lots"]
    assert lots["nettoyage"]["roles"] == ["nettoyage_stockage"]
    assert "role: nettoyage_stockage" in _lire("molecule/default/converge.yml")
    verif = _lire("molecule/default/verify.yml")
    assert "SystemMaxUse=1G" in verif and "fusion ok" in verif and "nettoyage_instance.txt" in verif


def _faux_releve():
    """Relevé fabriqué d'après les faits du VPS du 19/12 (images de LiteLLM et de Holmes sans étiquette, volume
    open-webui sans conteneur, image zepai sans étiquette construite ici)."""
    du = [
        "#df 96000000000 83520000000 12480000000 87%",
        "#journald Archived and active journals take up 1.9G in the file system.",
        "apt : paquets téléchargés (/var/cache/apt)\t300000000\toui : cache de paquets\tapt-get clean (root)",
        "journald : journaux (/var/log/journal)\t1900000000\tjournal : historique\tjournalctl --vacuum-size=<taille> (root)",
        "npm : cache (/home/godadmin/.npm/_cacache)\t2000000000\toui : cache\tnpm cache clean --force",
        "dossier /home/godadmin/sauvegardes/restic-tour\t15000000000\tNON : pas un cache\taucune : décision d'Ocyan",
    ]
    images = [
        {"Containers": "0", "CreatedAt": "2026-12-10 10:00:00 +0000 UTC", "ID": "sha256:" + "a" * 64,
         "Repository": "ghcr.io/berriai/litellm", "Tag": "<none>", "Size": "3.78GB", "UniqueSize": "3.1GB"},
        {"Containers": "0", "CreatedAt": "2026-12-11 10:00:00 +0000 UTC", "ID": "sha256:" + "b" * 64,
         "Repository": "zepai/knowledge-graph-mcp", "Tag": "<none>", "Size": "10.2GB", "UniqueSize": "10.2GB"},
        {"Containers": "1", "CreatedAt": "2026-12-12 10:00:00 +0000 UTC", "ID": "sha256:" + "c" * 64,
         "Repository": "g0dm0d3-api", "Tag": "latest", "Size": "2.64GB", "UniqueSize": "2.64GB"},
        {"Containers": "0", "CreatedAt": "2026-11-12 10:00:00 +0000 UTC", "ID": "sha256:" + "d" * 64,
         "Repository": "zenika/alpine-chrome", "Tag": "latest", "Size": "960MB", "UniqueSize": "960MB"},
    ]
    df = {"Images": images,
          "Containers": [{"Names": "vieux", "Image": "alpine:3.20", "State": "exited", "Status": "Exited (0)", "Size": "4.1kB"},
                         {"Names": "litellm", "Image": "x", "State": "running", "Status": "Up", "Size": "1MB"}],
          "Volumes": [{"Name": "open-webui", "Links": "0", "Size": "1.1GB"}, {"Name": "redis", "Links": "1", "Size": "5MB"}],
          "BuildCache": [{"InUse": "false", "Size": "1.5GB"}, {"InUse": "true", "Size": "9GB"}]}
    docker = ["#pilote overlay2", "#df " + json.dumps(df),
              '#image "sha256:%s" ["ghcr.io/berriai/litellm@sha256:%s"]' % ("a" * 64, "e" * 64),
              '#image "sha256:%s" null' % ("b" * 64),
              '#image "sha256:%s" []' % ("c" * 64),
              '#image "sha256:%s" ["zenika/alpine-chrome@sha256:%s"]' % ("d" * 64, "f" * 64)]
    return du, docker


def _rendre(**plus):
    pytest.importorskip("ansible")
    from ansible.parsing.dataloader import DataLoader
    from ansible.template import Templar
    try:
        from ansible.template import trust_as_template
    except ImportError:  # ansible-core < 2.19
        def trust_as_template(x):
            return x
    du, docker = _faux_releve()
    variables = {"inventory_hostname": "vps", "nettoyage_du": {"stdout_lines": du},
                 "nettoyage_docker_releve": {"stdout_lines": docker}, "nettoyage_wsl_sparse": False,
                 "nettoyage_reglages": ["Docker réglages actifs : oui"], "nettoyage_echec": ""}
    variables.update(plus)
    source = _lire("roles/nettoyage_stockage/templates/nettoyage.txt.j2")
    return Templar(loader=DataLoader(), variables=variables).template(trust_as_template(source))


def _section(texte, debut):
    i = texte.index("== " + debut)
    j = texte.find("\n== ", i + 3)
    return texte[i:j if j > 0 else None]


def test_inventaire_classe_reproductible_ou_non_et_donne_la_commande():
    t = _rendre()
    oui = _section(t, "Caches et copies reproductibles")
    non = _section(t, "Pas un cache ni reproductible")
    # Image sans étiquette mais tirée d'un registre : re-tirable par son empreinte.
    assert "ghcr.io/berriai/litellm:<none>" in oui and "re-tirable par empreinte ghcr.io/berriai/litellm@sha256:" in oui
    assert "zenika/alpine-chrome:latest" in oui and "docker image rm dddddddddddd" in oui
    # Image construite ici sans étiquette, volume sans conteneur, conteneur arrêté, dossier de sauvegarde : NON.
    assert "zepai/knowledge-graph-mcp:<none>" in non and "10.2 GB" in non
    assert "volume sans conteneur open-webui | 1.1 GB | NON" in non and "docker volume rm open-webui" in non
    assert "conteneur arrêté vieux" in non and "restic-tour" in non
    assert "redis" not in t and "g0dm0d3-api" not in _section(t, "Caches et copies reproductibles")
    # Image utilisée par un conteneur : gardée, comptée à part. Cache de construction : seulement l'inutilisé.
    assert "images utilisées par un conteneur : 1 (2.6 GB, gardées)" in t
    assert "cache de construction inutilisé (1 entrées) | 1.5 GB | oui" in oui
    assert "Disque / : 83.5 GB utilisés sur 96.0 GB (87%)" in t
    assert "1.9G" in t and "rien n'est retiré" in t


def test_inventaire_dit_l_echec_et_le_magasin_de_containerd():
    du, docker = _faux_releve()
    docker[0] = "#pilote overlayfs"
    t = _rendre(nettoyage_docker_releve={"stdout_lines": docker}, nettoyage_echec="tâche X : refusé",
                inventory_hostname="portable_linux")
    assert "ÉCHEC du rôle ce passage (le passage root a continué) : tâche X : refusé" in t
    assert "magasin d'images de containerd" in _section(t, "À confirmer")
    assert "WSL2 sparse VHD : non posé, exprès" in t
