"""Déplacement du SSD de la tour vers son disque dur (oui écrit d'Ocyan, 19/12 06:14Z : « Parfait pour le déplacement de
sauvegarde SSD de 30 Go. Je dis oui. Et parfait pour l'environnement Python »).

Avant : SSD de la tour à 96 % (4,5 Go libres le 19/12 01:03 ET, +1,5 point par heure) ; sauvegarde-ssd (30 Go),
laya/venv (7 Go) et ~/.cache/huggingface (2 Go) sur le SSD, /mnt/hdd à 1,7 To libres. Aucun rôle ne les déplace.
Après : le rôle hdd_deplacement (play de la tour) copie chaque dossier avec rsync, vérifie la copie (--checksum à blanc,
zéro ligne, et mêmes comptes), puis seulement retire l'original par son chemin complet littéral et pose un lien
symbolique à sa place. Rouge sur main : le rôle n'existe pas.
"""
import os
import subprocess
import tempfile
import time

import yaml

from conftest import RACINE

ROLE = os.path.join(RACINE, "roles", "hdd_deplacement")


def _yaml(*parties):
    with open(os.path.join(RACINE, *parties), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _taches(nom):
    return _yaml("roles", "hdd_deplacement", "tasks", nom)


def _toutes(taches):
    for t in taches or []:
        yield t
        for cle in ("block", "rescue", "always"):
            yield from _toutes(t.get(cle))


def _argv(t):
    return [str(x) for x in (t.get("ansible.builtin.command") or {}).get("argv", [])]


def test_role_joue_sur_la_tour_seulement():
    plays = _yaml("site.yml")
    ou = [p for p in plays if any(isinstance(r, dict) and r.get("role") == "hdd_deplacement" for r in p.get("roles") or [])]
    assert [p["hosts"] for p in ou] == ["tour"]
    r = [r for r in ou[0]["roles"] if isinstance(r, dict) and r.get("role") == "hdd_deplacement"][0]
    assert r["tags"] == ["hdd"]
    assert "passage_saute" in r["when"]
    # Le play note son commit après le rôle : un déplacement pas fini (processus, passage root attendu) le fait rejouer.
    assert any("passage_fin" in str(t) for t in ou[0].get("post_tasks") or [])


def test_liste_en_chemins_complets_litteraux():
    d = _yaml("roles", "hdd_deplacement", "defaults", "main.yml")
    assert d["hdd_deplacement_maison"] == "/home/godadmin"
    assert d["hdd_deplacement_racine"] == "/mnt/hdd/depuis-ssd"
    sources = [m["source"] for m in d["hdd_deplacement_liste"]]
    assert sources == ["/home/godadmin/sauvegarde-ssd", "/home/godadmin/laya/venv", "/home/godadmin/.cache/huggingface"]
    for m in d["hdd_deplacement_liste"]:
        assert "{{" not in m["source"] and "{{" not in m["destination"]
        assert m["destination"].startswith("/mnt/hdd/depuis-ssd/")
    assert d["hdd_deplacement_exiger_montage"] is True


def test_copie_rsync_officielle_sans_options_dangereuses():
    copie = [t for t in _toutes(_taches("deplacer.yml")) if "-aHAX" in _argv(t)]
    assert len(copie) == 1
    a = _argv(copie[0])
    for o in ("--numeric-ids", "--no-inc-recursive", "--delete"):
        assert o in a, o
    for interdit in ("--sparse", "-S", "--append", "--append-verify", "--inplace", "--remove-source-files"):
        assert interdit not in a, interdit
    assert a[-2] == "{{ hdd_dep.source }}/" and a[-1] == "{{ hdd_dep.destination }}/"
    # Coupée par timeout (coreutils) sous task_timeout d'ansible.cfg : code 124 = reprise au passage suivant, pas rouge.
    assert a[:3] == ["timeout", "--kill-after=60", "{{ hdd_deplacement_delai_s }}"]
    d = _yaml("roles", "hdd_deplacement", "defaults", "main.yml")
    assert d["hdd_deplacement_delai_s"] + 120 + 60 < 1200
    coupee = [t for t in _toutes(_taches("deplacer.yml")) if t.get("when") == "hdd_copie.rc == 124"]
    assert coupee and coupee[0]["ansible.builtin.set_fact"]["hdd_etat"] == "suite"


def test_verification_avant_le_seul_retrait():
    taches = list(_toutes(_taches("deplacer.yml")))
    noms = [t.get("name", "") for t in taches]
    verif = [i for i, t in enumerate(taches) if "-aHAXn" in _argv(t)]
    assert len(verif) == 1
    a = _argv(taches[verif[0]])
    assert "--checksum" in a and "--itemize-changes" in a and "--delete" in a
    retraits = [i for i, t in enumerate(taches)
                if (t.get("ansible.builtin.file") or {}).get("state") == "absent"]
    assert len(retraits) == 1, "un seul retrait dans tout le rôle"
    r = taches[retraits[0]]
    assert r["ansible.builtin.file"]["path"] == "{{ hdd_dep.source }}"
    assert r["when"] == "hdd_etat == 'a-copier'"
    assert verif[0] < retraits[0]
    # Le résultat de la vérification décide : « ok » seulement avec zéro ligne et les mêmes comptes des deux côtés.
    res = [t for t in taches if t.get("name") == "Résultat de la vérification"][0]
    expr = res["ansible.builtin.set_fact"]["hdd_verif"]
    assert "hdd_verif_rsync.stdout | trim | length == 0" in expr
    assert "hdd_compte.stdout_lines[0] == hdd_compte.stdout_lines[1]" in expr
    # Garde juste avant le retrait : chemin complet sous la maison, jamais la maison, copie vérifiée.
    garde = taches[retraits[0] - 1]
    assert "ansible.builtin.assert" in garde
    conds = " ".join(garde["ansible.builtin.assert"]["that"])
    assert "^/home/" in conds and "hdd_dep.source != hdd_deplacement_maison" in conds
    assert "hdd_verif.startswith('ok')" in conds
    # Processus relus entre la vérification et le retrait.
    proc = [i for i, n in enumerate(noms) if n.startswith("Processus qui utilisent le dossier (relu")]
    assert proc and verif[0] < proc[0] < retraits[0]


def test_lien_symbolique_a_l_ancien_chemin():
    lien = [t for t in _toutes(_taches("deplacer.yml"))
            if (t.get("ansible.builtin.file") or {}).get("state") == "link"]
    assert len(lien) == 1
    f = lien[0]["ansible.builtin.file"]
    assert f["path"] == "{{ hdd_dep.source }}" and f["src"] == "{{ hdd_dep.destination }}"
    assert f["force"] is False


def test_dossier_du_disque_dur_par_le_passage_root():
    main = _taches("main.yml")
    imp = [t for t in main if t.get("ansible.builtin.import_tasks") == "racine.yml"]
    assert len(imp) == 1 and imp[0]["tags"] == ["root"]
    racine = _taches("racine.yml")
    apt = [t for t in racine if "ansible.builtin.apt" in t][0]
    assert apt["ansible.builtin.apt"]["name"] == "rsync" and apt["retries"] >= 3
    dossier = [t for t in racine if (t.get("ansible.builtin.file") or {}).get("state") == "directory"][0]
    assert dossier["ansible.builtin.file"]["owner"] == "{{ utilisateur }}"
    # 19/12 (passage root) : la condition de montage est hdd_r_monte (findmnt de hdd_racine_montage, tour seulement).
    assert dossier["when"] == "hdd_r_monte | bool", "jamais créé sur le SSD sans /mnt/hdd monté"
    monte = [t for t in racine if "hdd_r_monte" in (t.get("ansible.builtin.set_fact") or {})][0]
    assert "hdd_racine_montage.stdout" in monte["ansible.builtin.set_fact"]["hdd_r_monte"]


def test_preuve_recopiee_sur_le_vps():
    main = _taches("main.yml")
    d = _yaml("roles", "hdd_deplacement", "defaults", "main.yml")
    assert d["hdd_deplacement_preuve_vps"] == "{{ dossier_empire }}/etat/hdd_deplacement.txt"
    copie = [t for t in main if (t.get("ansible.builtin.copy") or {}).get("dest") == "{{ hdd_deplacement_preuve_vps }}"]
    assert copie and copie[0]["delegate_to"] == "{{ hdd_deplacement_vps }}"
    rejoue = [t for t in main if "passage_a_rejouer" in (t.get("ansible.builtin.set_fact") or {})]
    assert rejoue


def test_releve_des_processus_voit_un_processus_dans_le_dossier():
    """Le relevé /proc du rôle, joué pour de vrai : un processus dont le dossier courant est dans la source est vu,
    un dossier voisin au nom plus long ne l'est pas."""
    t = [x for x in _toutes(_taches("deplacer.yml")) if x.get("name") == "Processus qui utilisent le dossier (/proc, sans root ; avant la copie)"][0]
    script = t["ansible.builtin.shell"]
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "venv")
        os.makedirs(os.path.join(src, "lib"))
        os.makedirs(os.path.join(d, "venv-autre"))
        p = subprocess.Popen(["sleep", "30"], cwd=os.path.join(src, "lib"))
        try:
            time.sleep(0.2)
            vu = subprocess.run(["bash", "-c", script], env=dict(os.environ, HDD_SOURCE=src),
                                capture_output=True, text=True, check=True).stdout
            assert "%d cwd %s/lib" % (p.pid, src) in vu
            rien = subprocess.run(["bash", "-c", script], env=dict(os.environ, HDD_SOURCE=os.path.join(d, "venv-autre")),
                                  capture_output=True, text=True, check=True).stdout
            assert str(p.pid) not in rien
        finally:
            p.kill()
            p.wait()


def test_garde_des_droits_voit_un_fichier_illisible():
    t = [x for x in _toutes(_taches("deplacer.yml")) if x.get("register") == "hdd_droits"][0]
    argv = [str(a) for a in t["ansible.builtin.command"]["argv"]]
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "s", "p"))
        f = os.path.join(d, "s", "p", "f")
        open(f, "w").close()
        moi = subprocess.run(["id", "-un"], capture_output=True, text=True, check=True).stdout.strip()
        a = [x.replace("{{ hdd_dep.source }}", os.path.join(d, "s"))
             .replace("{{ ansible_facts.user_id | default(ansible_facts.env.USER) }}", moi) for x in argv]
        assert subprocess.run(a, capture_output=True, text=True, check=True).stdout == ""
        if os.geteuid() != 0:  # root lit tout : l'essai du fichier illisible n'a de sens que sans root
            os.chmod(f, 0)
            assert f in subprocess.run(a, capture_output=True, text=True, check=True).stdout


def test_erreurs_connues_et_molecule():
    assert os.path.isfile(os.path.join(RACINE, "docs", "erreurs_connues", "hdd_deplacement.md"))
    import json
    lots = json.load(open(os.path.join(RACINE, "molecule", "default", "lots.json"), encoding="utf-8"))
    assert "hdd_deplacement" in lots["lots"]["disque"]["roles"]
    verify = open(os.path.join(RACINE, "molecule", "default", "verify.yml"), encoding="utf-8").read()
    assert "original retiré oui" in verify
