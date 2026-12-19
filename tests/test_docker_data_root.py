"""Ocyan 19/12 06:14Z (son oui écrit) : « Déplacer le stockage Docker avec les réglages officiels de Docker. Parfait
aussi. » SSD de la tour à 96 %, environ 43 Go de Docker. Rôle docker_data_root : réglage officiel data-root vers le
disque dur /mnt/hdd/docker, seulement sur la tour, par le passage root ; copie, vérification, puis retrait de
l'original. Les volumes de Langfuse (liés par bind au disque dur) ne sont ni copiés ni retirés. Rouge sur main."""
import os

import yaml

from conftest import RACINE

ROLE = RACINE + "/roles/docker_data_root"


def _taches(nom):
    return yaml.safe_load(open(ROLE + "/tasks/" + nom, encoding="utf-8"))


def _toutes(taches):
    for t in taches or []:
        yield t
        for cle in ("block", "rescue", "always"):
            yield from _toutes(t.get(cle))


def _argv(t):
    return (t.get("ansible.builtin.command") or {}).get("argv") or []


def test_play_root_seulement_sur_la_tour_apres_gitops_racine():
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    noms = [p.get("name") for p in plays]
    jeu = [p for p in plays if "docker_data_root" in str(p.get("roles"))]
    assert len(jeu) == 1
    assert jeu[0]["hosts"] == "tour"
    assert "root" in jeu[0]["tags"] and "docker_data_root" in jeu[0]["tags"]
    racine = [i for i, n in enumerate(noms) if n and n.startswith("Réconciliation root")][0]
    assert noms.index(jeu[0]["name"]) > racine, "un échec ici ne doit retirer la tour d'aucun autre play root"
    d = yaml.safe_load(open(ROLE + "/defaults/main.yml", encoding="utf-8"))
    assert d["docker_data_root_hotes"] == ["tour"]
    assert d["docker_data_root_ancien"] == "/var/lib/docker"
    assert d["docker_data_root_cible"] == "/mnt/hdd/docker"
    main = _taches("main.yml")
    assert "inventory_hostname in docker_data_root_hotes" in str(main[0]["when"])


def test_rien_change_pendant_l_essai_a_blanc():
    main = list(_toutes(_taches("main.yml")))
    migration = [t for t in main if t.get("ansible.builtin.import_tasks") == "migration.yml"][0]
    nettoyage = [t for t in main if t.get("ansible.builtin.import_tasks") == "nettoyage.yml"][0]
    assert "not ansible_check_mode" in migration["when"] and "docker_data_root_migrer" in migration["when"]
    assert "not ansible_check_mode" in nettoyage["when"]
    for t in _toutes(_taches("releve.yml")):
        if "ansible.builtin.command" in t or "ansible.builtin.shell" in t:
            assert t.get("check_mode") is False and t.get("changed_when") is False, t["name"]


def test_copies_sans_traverser_les_montages_et_verification_a_zero_ligne():
    taches = list(_toutes(_taches("migration.yml")))
    rsyncs = [t for t in taches if _argv(t)[:1] == ["rsync"]]
    assert len(rsyncs) == 3
    for t in rsyncs:
        a = _argv(t)
        assert "-x" in a and "--numeric-ids" in a and any(o.startswith("-aHAX") for o in a)
        assert a[-2] == "/var/lib/docker/" and a[-1] == "{{ docker_data_root_cible }}/"
    chaud, final, verif = rsyncs
    assert "--delete" not in _argv(chaud) and "24" in str(chaud["failed_when"])
    assert "--delete" in _argv(final) and "failed_when" not in final
    v = _argv(verif)
    assert "-aHAXn" in v and "--checksum" in v and "--itemize-changes" in v and "--delete" in v
    assert "stdout" in verif["failed_when"] and "length > 0" in verif["failed_when"]
    noms = [t.get("name") for t in taches]
    ordre = [noms.index(n) for n in (verif["name"],
                                     [n for n in noms if n and n.startswith("Repère « copie vérifiée »")][0],
                                     [n for n in noms if n and n.startswith("Réglage officiel data-root posé")][0],
                                     "Docker relancé sur le disque dur")]
    assert ordre == sorted(ordre), "data-root posé seulement après la vérification"
    arret = [t for t in taches if t.get("name", "").startswith("Plus aucun montage sous /var/lib/docker")][0]
    assert "^/var/lib/docker(/|$)" in arret["failed_when"]


def test_daemon_json_fusionne_valide_et_remis_au_retour():
    taches = list(_toutes(_taches("migration.yml")))
    nouveau = [t for t in taches if "daemon.json.nouveau" in str((t.get("ansible.builtin.copy") or {}).get("dest"))][0]
    c = nouveau["ansible.builtin.copy"]
    assert "docker_data_root_json | combine({'data-root': docker_data_root_cible})" in c["content"]
    assert c["validate"] == "dockerd --validate --config-file %s"
    assert any("daemon.json.avant" in str((t.get("ansible.builtin.copy") or {}).get("dest")) for t in taches)
    texte_retour = open(ROLE + "/tasks/retour.yml", encoding="utf-8").read()
    assert "daemon.json.avant" in texte_retour and "daemon.json.absent" in texte_retour
    bascule = [t for t in _taches("migration.yml") if "rescue" in t][0]
    assert any(t.get("ansible.builtin.import_tasks") == "retour.yml" for t in bascule["rescue"])
    assert any("ansible.builtin.fail" in t for t in bascule["rescue"])
    depot = [t for t in taches if "RequiresMountsFor" in str(t.get("ansible.builtin.copy"))]
    assert depot and "docker_data_root_dropin" in depot[0]["ansible.builtin.copy"]["dest"]


def test_retrait_garde_sur_le_chemin_litteral_apres_verification():
    taches = _taches("nettoyage.yml")
    bloc = [t for t in taches if "block" in t][0]
    assert "docker_data_root_verifie.stat.exists" in bloc["when"]
    interieur = list(_toutes(bloc["block"]))
    retrait = [t for t in interieur if "find /var/lib/docker" in str((t.get("ansible.builtin.shell") or {}).get("cmd"))]
    assert len(retrait) == 1
    cmd = retrait[0]["ansible.builtin.shell"]["cmd"]
    assert "{{" not in cmd, "chemin littéral, jamais une variable qui pourrait être vide"
    assert "find /var/lib/docker -xdev -mindepth 1 -maxdepth 1 -exec rm -rf --one-file-system -- {} +" in cmd
    # Un montage lié du même disque passe -xdev : la table des montages est relue dans la même commande.
    garde_montage = cmd.index("findmnt -rn -o TARGET | grep -E '^/var/lib/docker(/|$)'")
    assert garde_montage < cmd.index("find /var/lib/docker") and "exit 3" in cmd
    assert retrait[0]["when"] == "docker_data_root_retirer | bool"
    garde = [t for t in interieur if "ansible.builtin.assert" in t][0]
    assert "docker_data_root_ancien == '/var/lib/docker'" in garde["ansible.builtin.assert"]["that"]
    assert interieur.index(garde) < interieur.index(retrait[0])
    permis = [t for t in interieur if "docker_data_root_retirer" in (t.get("ansible.builtin.set_fact") or {})][0]
    cond = permis["ansible.builtin.set_fact"]["docker_data_root_retirer"]
    for morceau in ("docker_data_root_cible", "docker_data_root_manquants | length == 0",
                    "docker_data_root_nomad_sain", "docker_data_root_restants | length == 0", "Options.device"):
        assert morceau in cond, morceau


def test_langfuse_et_montages_inexpliques_arretent_tout():
    texte = open(ROLE + "/tasks/releve.yml", encoding="utf-8").read()
    assert "selectattr('Options.device', 'defined')" in texte
    assert "montages inexpliqués" in texte and "io.containerd.snapshotter" in texte and "LiveRestoreEnabled" in texte
    assert "docker_data_root_fs_acceptes" in texte and "FragmentPath" in texte


def test_preuve_recopiee_et_trivy_saute_le_nouveau_dossier():
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    taches = [t for p in plays if p.get("name") == "Contrôleur, début du passage lancé par la tour"
              for t in p.get("tasks") or []]
    lecture = [t for t in taches if t.get("name", "").startswith("Bilan, délais et CPU du passage précédent lus")][0]
    assert "/var/lib/empire-ia/docker_data_root.txt" in str(lecture["loop"])
    trivy = open(RACINE + "/nomad/jobs/trivy.nomad.hcl", encoding="utf-8").read()
    assert "/mnt/hdd/docker" in trivy
    assert os.path.isfile(RACINE + "/docs/erreurs_connues/docker_data_root.md")
