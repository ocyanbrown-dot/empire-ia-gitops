"""Passage root du déplacement SSD vers disque dur (19/12, après le résultat lu sur la tour à 07:19:12Z).

Avant : /home/godadmin/sauvegarde-ssd (environ 30 Go, SSD de la tour à 89 %) restait BLOQUÉ : « fichier d'un autre compte
ou illisible : .../projects/empire-quarantaine/empire-ia-ghost-20261205/Empire IA - Ghost (rien copié, rien retiré) ».
Le passage utilisateur (godadmin) ne peut ni copier ce fichier avec son propriétaire ni le retirer, et le rôle tombait
rouge à chaque passage. Le passage root ne faisait que rsync et le dossier du disque dur.
Après : le passage root (gitops_racine, --tags root, tour seulement) déplace les dossiers que godadmin ne peut pas faire,
avec les mêmes gardes (chemins littéraux, disque monté, place, /proc, copie vérifiée avant le seul retrait) ; rsync en
root garde les propriétaires, sans chown ni chmod des données ; le lien de l'ancien chemin est à godadmin. Le passage
utilisateur marque ce dossier « laissé au passage root » (pas rouge) et joint le journal root à la preuve du VPS.
Rouge sur main : tasks/racine_deplacer.yml n'existe pas, et le passage utilisateur met ce dossier en « bloque ».
"""
import os

import yaml

from conftest import RACINE

TACHES = os.path.join(RACINE, "roles", "hdd_deplacement", "tasks")


def _taches(nom):
    with open(os.path.join(TACHES, nom), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _defauts():
    with open(os.path.join(RACINE, "roles", "hdd_deplacement", "defaults", "main.yml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _toutes(taches):
    for t in taches or []:
        yield t
        for cle in ("block", "rescue", "always"):
            yield from _toutes(t.get(cle))


def _argv(t):
    return [str(x) for x in (t.get("ansible.builtin.command") or {}).get("argv", [])]


def _whens(t):
    w = t.get("when", [])
    return [w] if isinstance(w, str) else list(w)


def test_passage_root_inclut_le_deplacement_avec_l_etiquette_root():
    racine = _taches("racine.yml")
    inc = [t for t in racine if "ansible.builtin.include_tasks" in t]
    assert len(inc) == 1
    i = inc[0]["ansible.builtin.include_tasks"]
    assert i["file"] == "racine_deplacer.yml"
    # Sans apply, --tags root sauterait les tâches incluses (seul l'include porte l'étiquette héritée de l'import).
    assert "root" in i["apply"]["tags"] and i["apply"]["become"] is True
    assert inc[0]["loop"] == "{{ hdd_deplacement_liste }}"
    assert "not ansible_check_mode" in _whens(inc[0]), "jamais pendant l'essai à blanc de gitops_racine"
    assert "hdd_r_monte | bool" in _whens(inc[0])
    # Tour seulement, disque dur monté sous la racine des copies (ou Molecule, qui joue la tour).
    monte = [t for t in racine if "hdd_r_monte" in (t.get("ansible.builtin.set_fact") or {})][0]
    expr = monte["ansible.builtin.set_fact"]["hdd_r_monte"]
    assert "inventory_hostname == hdd_deplacement_hote" in expr and "hdd_racine_montage.stdout" in expr
    assert _defauts()["hdd_deplacement_hote"] == "tour"
    # Les gardes de main.yml ne jouent pas au passage root : refaites ici, sur chaque entrée de la liste.
    garde = [t for t in racine if "ansible.builtin.assert" in t][0]
    conds = " ".join(garde["ansible.builtin.assert"]["that"])
    assert "^/home/[a-z_][a-z0-9_-]*/" in conds and "item.destination.startswith(hdd_deplacement_racine ~ '/')" in conds
    assert garde["loop"] == "{{ hdd_deplacement_liste }}"
    # Bloqué ou non conforme = passage root rouge ; coupé ou occupé = repris au passage root suivant.
    fail = [t for t in racine if "ansible.builtin.fail" in t][0]
    assert "['bloque', 'echec']" in fail["when"]


def test_root_ne_prend_que_ce_que_godadmin_ne_peut_pas_faire():
    d = list(_toutes(_taches("racine_deplacer.yml")))
    droits = [t for t in d if t.get("register") == "hdd_r_droits"]
    assert len(droits) == 1
    a = _argv(droits[0])
    assert a[:4] == ["runuser", "-u", "{{ utilisateur }}", "--"]
    # Le même find que le passage utilisateur, joué sous godadmin : ce qu'il voit est ce qui bloque godadmin.
    user = [t for t in _toutes(_taches("deplacer.yml")) if t.get("register") == "hdd_droits"][0]
    ua = [x.replace("{{ ansible_facts.user_id | default(ansible_facts.env.USER) }}", "{{ utilisateur }}") for x in _argv(user)]
    assert a[4:] == ua
    laisse = [t for t in d if (t.get("ansible.builtin.set_fact") or {}).get("hdd_etat") == "utilisateur"]
    assert laisse and "hdd_r_droits.stdout | default('') | trim | length == 0" in _whens(laisse[0])
    # Déjà un lien vers sa copie = rien.
    depart = [t for t in d if t.get("name") == "Racine, état de départ de ce dossier"][0]
    assert "'deja' if" in depart["ansible.builtin.set_fact"]["hdd_etat"]


def test_copie_root_garde_les_proprietaires_et_verifie_avant_le_seul_retrait():
    d = list(_toutes(_taches("racine_deplacer.yml")))
    copie = [i for i, t in enumerate(d) if "-aHAX" in _argv(t)]
    verif = [i for i, t in enumerate(d) if "-aHAXn" in _argv(t)]
    assert len(copie) == 1 and len(verif) == 1
    a = _argv(d[copie[0]])
    assert a[:3] == ["timeout", "--kill-after=60", "{{ hdd_deplacement_delai_s }}"]
    assert a[3:6] == ["nice", "-n", "19"] and a[6:10] == ["ionice", "-c", "2", "-n"]
    for o in ("--numeric-ids", "--no-inc-recursive", "--delete"):
        assert o in a, o
    for interdit in ("--sparse", "-S", "--append", "--append-verify", "--inplace", "--remove-source-files",
                     "--no-owner", "--no-group", "--chown", "--chmod", "--usermap"):
        assert interdit not in a, interdit
    assert a[-2:] == ["{{ hdd_dep.source }}/", "{{ hdd_dep.destination }}/"]
    v = _argv(d[verif[0]])
    for o in ("--numeric-ids", "--checksum", "--itemize-changes", "--delete"):
        assert o in v, o
    coupee = [t for t in d if t.get("when") == "hdd_r_copie.rc == 124"]
    assert coupee and coupee[0]["ansible.builtin.set_fact"]["hdd_etat"] == "suite"
    res = [t for t in d if t.get("name") == "Racine, résultat de la vérification"][0]
    expr = res["ansible.builtin.set_fact"]["hdd_verif"]
    assert "hdd_r_verif_rsync.stdout | trim | length == 0" in expr
    assert "hdd_r_compte.stdout_lines[0] == hdd_r_compte.stdout_lines[1]" in expr
    retraits = [i for i, t in enumerate(d) if (t.get("ansible.builtin.file") or {}).get("state") == "absent"]
    assert len(retraits) == 1, "un seul retrait au passage root"
    r = d[retraits[0]]
    assert r["ansible.builtin.file"]["path"] == "{{ hdd_dep.source }}" and r["when"] == "hdd_etat == 'a-copier'"
    assert verif[0] < retraits[0]
    garde = d[retraits[0] - 1]
    conds = " ".join(garde["ansible.builtin.assert"]["that"])
    assert "^/home/[a-z_][a-z0-9_-]*/" in conds and "hdd_dep.source != hdd_deplacement_maison" in conds
    assert "hdd_verif.startswith('ok')" in conds
    proc = [i for i, t in enumerate(d) if t.get("register") == "hdd_r_proc_avant"]
    assert proc and verif[0] < proc[0] < retraits[0]
    place = [i for i, t in enumerate(d) if t.get("register") == "hdd_r_place"]
    assert place and place[0] < copie[0]


def test_ni_chown_ni_chmod_des_donnees_lien_a_godadmin():
    d = list(_toutes(_taches("racine_deplacer.yml")))
    for t in d:
        a = _argv(t)
        for interdit in ("chown", "chmod", "setfacl", "chattr"):
            assert interdit not in a, (t.get("name"), interdit)
        f = t.get("ansible.builtin.file") or {}
        if f and f.get("state") != "link":
            assert not ({"owner", "group", "mode", "recurse"} & set(f)), t.get("name")
    lien = [t for t in d if (t.get("ansible.builtin.file") or {}).get("state") == "link"]
    assert len(lien) == 1
    f = lien[0]["ansible.builtin.file"]
    assert f["path"] == "{{ hdd_dep.source }}" and f["src"] == "{{ hdd_dep.destination }}"
    assert f["force"] is False and f["follow"] is False
    assert f["owner"] == "{{ utilisateur }}" and f["group"] == "{{ utilisateur }}"


def test_meme_releve_des_processus_que_le_passage_utilisateur():
    u = [t for t in _toutes(_taches("deplacer.yml")) if t.get("register") == "hdd_proc"][0]
    r = [t for t in _toutes(_taches("racine_deplacer.yml")) if t.get("register") == "hdd_r_proc"][0]
    r2 = [t for t in _toutes(_taches("racine_deplacer.yml")) if t.get("register") == "hdd_r_proc_avant"][0]
    assert r["ansible.builtin.shell"] == u["ansible.builtin.shell"] == r2["ansible.builtin.shell"]


def test_passage_utilisateur_laisse_le_dossier_au_passage_root_sans_rougir():
    d = list(_toutes(_taches("deplacer.yml")))
    apres = [t for t in d if "hdd_droits" in " ".join(_whens(t)) and "ansible.builtin.set_fact" in t]
    assert len(apres) == 1
    assert apres[0]["ansible.builtin.set_fact"]["hdd_etat"] == "racine"
    assert "laissé au passage root" in apres[0]["ansible.builtin.set_fact"]["hdd_raison"]
    main = _taches("main.yml")
    fail = [t for t in main if "ansible.builtin.fail" in t][0]
    assert "racine" not in fail["when"]
    rejoue = [t for t in main if "passage_a_rejouer" in (t.get("ansible.builtin.set_fact") or {})][0]
    assert "'racine'" in " ".join(_whens(rejoue)), "rejoué tant que root n'a pas fini, pour recopier sa preuve"
    ecrire = [t for t in main if "hdd_a_ecrire" in (t.get("ansible.builtin.set_fact") or {})][0]
    assert "' : racine'" in ecrire["ansible.builtin.set_fact"]["hdd_a_ecrire"], "écrit une fois, pas à chaque passage"


def test_preuve_root_hors_de_la_maison_et_jointe_a_la_copie_du_vps():
    df = _defauts()
    j = df["hdd_deplacement_journal_racine"]
    assert j.startswith("/var/lib/") and not j.startswith(df["hdd_deplacement_maison"] + "/")
    racine = _taches("racine.yml")
    ecrit = [t for t in racine if (t.get("ansible.builtin.copy") or {}).get("dest") == "{{ hdd_deplacement_journal_racine }}"]
    assert ecrit and ecrit[0]["ansible.builtin.copy"]["mode"] == "0644"
    assert "passage root" in ecrit[0]["ansible.builtin.copy"]["content"]
    main = _taches("main.yml")
    lu = [t for t in main if (t.get("ansible.builtin.slurp") or {}).get("src") == "{{ hdd_deplacement_journal_racine }}"]
    assert lu and lu[0]["register"] == "hdd_journal_racine"
    copie = [t for t in main if (t.get("ansible.builtin.copy") or {}).get("dest") == "{{ hdd_deplacement_preuve_vps }}"][0]
    assert "hdd_journal_racine.content" in copie["ansible.builtin.copy"]["content"]


def test_kedb_et_molecule():
    kedb = open(os.path.join(RACINE, "docs", "erreurs_connues", "hdd_deplacement.md"), encoding="utf-8").read()
    assert "07:19" in kedb and "Empire IA - Ghost" in kedb
    conv = open(os.path.join(RACINE, "molecule", "default", "converge.yml"), encoding="utf-8").read()
    assert "hdd_deplacement_hote: instance" in conv and "owner: root" in conv
    verify = open(os.path.join(RACINE, "molecule", "default", "verify.yml"), encoding="utf-8").read()
    assert "/var/lib/empire-ia/hdd_deplacement_racine.txt" in verify and "root 600" in verify
