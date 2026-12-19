"""Passage root de la tour arrêté à l'essai à blanc (19/12, sonde Gatus gitops/racine-tour rouge « essai » à 08:51:45Z).

Avant : la minuterie root de la tour lance d'abord `ansible-playbook site.yml --tags root --limit tour --check` et
n'applique RIEN si une tâche échoue. Deux classes de pannes passaient les barrières sans être vues :
1. une tâche root qui lit ou écrit sous ~/empire-ia : sur la tour, c'est un montage sshfs (FUSE) de godadmin, que root
   ne peut ni lire ni écrire (stat en « Permission denied ») ; ex. l'archive de bpftune (stat, essai compris) et la
   preuve de docker_data_root (stat du dossier etat) ;
2. une commande enregistrée sans `check_mode: false`, sautée par l'essai à blanc (sortie vide), dont une tâche suivante
   jouée à blanc lit la sortie : l'essai prend alors une autre voie que l'application (ex. `apt-cache policy bpftune`
   vide = toujours la voie de l'archive).
Et le résumé du passage root n'arrivait jamais sur le VPS (journal root 0750, ~/empire-ia illisible par root).
Après : chaque tâche root qui peut jouer sur la tour est relue ici (même portée que --tags root --limit tour) ; le
résumé est écrit ligne par ligne dans /var/lib/empire-ia (lisible par tous) et recopié par le premier play de site.yml.
Rouge sur main : bpftune (stat sans garde, apt-cache policy sauté à blanc), docker_data_root (preuve sous ~/empire-ia),
script sans /var/lib/empire-ia, site.yml qui lit encore ~/empire-ia/etat/resume_gitops_racine_tour.txt.
"""
import os
import re

import yaml

from conftest import RACINE

HOTE = "tour"
MODULES_CHEMIN = ("path", "src", "dest", "chdir", "creates", "removes")
LECTURE_SEULE = {"stat", "slurp", "find"}
COMMANDES = {"command", "shell"}
# Marques d'un montage sshfs de godadmin vu par root sur la tour.
SSHFS = re.compile(r"dossier_empire|/home/[^/]+/empire-ia(/|\b)|HOME\s*}}/empire-ia|~/empire-ia")


def _yaml(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _liste(x):
    if x is None:
        return []
    return x if isinstance(x, list) else [x]


def _groupes_de(hote):
    """Groupes de l'inventaire qui contiennent l'hôte (récursif sur children)."""
    inv = _yaml("inventory/hosts.yml")
    groupes = set()

    def visiter(nom, noeud, parents):
        noeud = noeud or {}
        if hote in (noeud.get("hosts") or {}):
            groupes.update(parents + [nom])
        for enfant, sous in (noeud.get("children") or {}).items():
            visiter(enfant, sous, parents + [nom])

    for nom, noeud in inv.items():
        visiter(nom, noeud, [])
    return groupes | {hote}


def _vise(hosts, noms):
    for motif in re.split(r"[:,]", str(hosts)):
        motif = motif.strip()
        if motif and not motif.startswith("!") and motif.lstrip("&") in noms:
            return True
    return False


def _module(t):
    for k in t:
        nom = k.split(".")[-1]
        if k.startswith("ansible.builtin.") or k in COMMANDES | LECTURE_SEULE | {"copy", "file", "template", "unarchive"}:
            return nom, t[k]
    return None, None


def _variables_sshfs():
    """Variables dont la valeur (défauts des rôles, group_vars) pointe sous ~/empire-ia."""
    noms = set()
    sources = ["group_vars/all.yml"] + [os.path.join("roles", r, "defaults", "main.yml")
                                       for r in os.listdir(os.path.join(RACINE, "roles"))]
    for s in sources:
        if not os.path.isfile(os.path.join(RACINE, s)):
            continue
        for k, v in (_yaml(s) or {}).items():
            if isinstance(v, str) and SSHFS.search(v):
                noms.add(k)
    return noms


def _taches_racine():
    """(fichier, tâche, conditions héritées) de chaque tâche root qui peut jouer sur la tour, comme --tags root."""
    noms = _groupes_de(HOTE)
    sortie = []

    def fichier(role, nom, racine, whens, vus):
        chemin = os.path.join("roles", role, "tasks", nom)
        if chemin in vus or not os.path.isfile(os.path.join(RACINE, chemin)):
            return
        bloc(_yaml(chemin) or [], role, chemin, racine, whens, vus | {chemin})

    def bloc(taches, role, chemin, racine, whens, vus):
        for t in taches:
            if not isinstance(t, dict):
                continue
            ici = racine or "root" in _liste(t.get("tags")) or "always" in _liste(t.get("tags"))
            w = whens + [str(x) for x in _liste(t.get("when"))]
            for k in ("block", "rescue", "always"):
                if k in t:
                    bloc(t[k], role, chemin, ici, w, vus)
            imp = t.get("ansible.builtin.import_tasks") or t.get("ansible.builtin.include_tasks") \
                or t.get("import_tasks") or t.get("include_tasks")
            if imp:
                cible = imp.get("file") if isinstance(imp, dict) else imp
                applique = "root" in _liste(((imp.get("apply") or {}) if isinstance(imp, dict) else {}).get("tags"))
                fichier(role, cible, ici or applique, w, vus)
                continue
            if ici and not any(k in t for k in ("block", "rescue", "always")):
                sortie.append((chemin, t, w))

    for play in _yaml("site.yml"):
        if not isinstance(play, dict) or not _vise(play.get("hosts", ""), noms):
            continue
        racine_play = "root" in _liste(play.get("tags"))
        for entree in play.get("roles") or []:
            role = entree if isinstance(entree, str) else entree.get("role") or entree.get("name")
            tags = [] if isinstance(entree, str) else _liste(entree.get("tags"))
            w = [] if isinstance(entree, str) else [str(x) for x in _liste(entree.get("when"))]
            fichier(role, "main.yml", racine_play or "root" in tags, w, frozenset())
    return sortie


def test_la_portee_suit_tags_root_limit_tour():
    """La portée relue couvre les rôles que --list-tasks --tags root --limit tour donne (le scan n'est pas vide)."""
    roles = {c.split("/")[1] for c, _, _ in _taches_racine()}
    assert {"bpftune", "docker_data_root", "hdd_deplacement", "nomad", "prefect_worker", "gitops_racine"} <= roles
    # Les tâches utilisateur de hdd_deplacement (deplacer.yml, sans root) ne sont pas dans la portée.
    assert not [c for c, _, _ in _taches_racine() if c.endswith("hdd_deplacement/tasks/deplacer.yml")]


def test_aucune_tache_root_de_la_tour_sous_le_montage_sshfs_sans_garde():
    """Classe 1 : root ne voit pas ~/empire-ia sur la tour. Lecture permise seulement en failed_when: false ; toute
    autre tâche doit être gardée par une variable *_lisible (calculée par cette lecture) dans ses conditions."""
    variables = _variables_sshfs()
    fautes = []
    for chemin, t, whens in _taches_racine():
        mod, args = _module(t)
        if not isinstance(args, dict):
            continue
        valeurs = " ".join(str(args.get(k, "")) for k in MODULES_CHEMIN)
        touche = SSHFS.search(valeurs) or any(re.search(r"\b%s\b" % re.escape(v), valeurs) for v in variables)
        if not touche:
            continue
        if mod in LECTURE_SEULE and t.get("failed_when") is False:
            continue
        if any(re.search(r"\w+_lisible\b", w) for w in whens):
            continue
        fautes.append(f"{chemin} : {t.get('name')}")
    assert not fautes, "tâches root de la tour sous ~/empire-ia (sshfs illisible par root) : " + " ; ".join(fautes)


def _a_blanc(whens):
    return not any("not ansible_check_mode" in w for w in whens)


def test_aucune_sortie_de_commande_sautee_a_blanc_lue_par_l_essai():
    """Classe 2 : une commande enregistrée sans check_mode: false est sautée par l'essai (sortie vide) ; une tâche
    suivante jouée aussi à blanc ne doit pas décider sur sa sortie (sauf « is not skipped » ou « | default » direct)."""
    taches = _taches_racine()
    fautes = []
    for i, (chemin, t, whens) in enumerate(taches):
        mod, _ = _module(t)
        if mod not in COMMANDES or "register" not in t or t.get("check_mode") is False or not _a_blanc(whens):
            continue
        var = t["register"]
        lu = re.compile(r"\b%s\.(stdout|stdout_lines|stderr|rc)\b(?!\s*\|\s*default)" % re.escape(var))
        for chemin2, t2, whens2 in taches[i + 1:]:
            if chemin2 != chemin or not _a_blanc(whens2):
                continue
            if any(re.search(r"\b%s is (not )?skipped" % re.escape(var), w) for w in whens2):
                continue
            if lu.search(yaml.safe_dump(t2, allow_unicode=True, width=10000)):
                fautes.append(f"{chemin} : {t.get('name')} -> {t2.get('name')}")
    assert not fautes, "sorties de commandes sautées à blanc lues par l'essai : " + " ; ".join(fautes)


def test_resume_root_public_et_recopie():
    gabarit = open(os.path.join(RACINE, "roles/gitops_racine/templates/empire-gitops-racine.sh.j2"), encoding="utf-8").read()
    defauts = _yaml("roles/gitops_racine/defaults/main.yml")
    assert defauts["gitops_racine_public"] == "/var/lib/empire-ia"
    assert 'PUB="{{ gitops_racine_public }}/resume_gitops_racine_$H.txt"' in gabarit
    assert "install -d -o root -g root -m 0755" in gabarit and "-m 0644 /dev/null \"$PUB\"" in gabarit
    # Chaque ligne du résumé va aussi dans le fichier public, au fil du passage.
    assert 'r() { echo "$*" >> "$R"; echo "$*" >> "$PUB"; }' in gabarit
    # Plus aucune ligne ajoutée à $R sans passer par r() (sinon absente du fichier public).
    assert not re.search(r'>>\s*"\$R"', gabarit.replace('r() { echo "$*" >> "$R";', ""))
    # Nom des tâches en échec au-dessus de leur erreur (3 premières), 5 lignes d'erreur au plus, 300 caractères.
    assert "extrait \"$J/essai.log\"" in gabarit and "extrait \"$J/application.log\"" in gabarit
    assert "/^TASK \\[/" in gabarit and "f < 3" in gabarit and "n < 5" in gabarit and "substr(t, 1, 300)" in gabarit
    plays = _yaml("site.yml")
    taches = [t for p in plays if p.get("name") == "Contrôleur, début du passage lancé par la tour" for t in p.get("tasks") or []]
    lecture = [t for t in taches if t.get("name", "").startswith("Bilan, délais et CPU du passage précédent lus")][0]
    boucle = str(lecture["loop"])
    assert "/var/lib/empire-ia/resume_gitops_racine_tour.txt" in boucle and "empire-ia/etat/resume_gitops_racine" not in boucle
    assert lecture.get("failed_when") is False


def test_extrait_donne_la_tache_au_dessus_de_son_erreur(tmp_path):
    """Le filtre awk du script, joué sur un journal d'Ansible : TASK [...] puis son fatal, 3 tâches au plus."""
    import subprocess
    gabarit = open(os.path.join(RACINE, "roles/gitops_racine/templates/empire-gitops-racine.sh.j2"), encoding="utf-8").read()
    corps = re.search(r"^extrait\(\) \{\n(.*?)\n\}", gabarit, re.S | re.M).group(1)
    awk = re.search(r"awk '(.*?)' \"\$1\"", corps, re.S).group(1)
    journal = tmp_path / "essai.log"
    lignes = []
    for i in range(5):
        lignes += [f"TASK [role : tâche {i}] *****", "FAILED - RETRYING: [tour]: role : tâche (4 retries left).",
                   f"fatal: [tour]: FAILED! => {{\"msg\": \"{'x' * 400}\"}}", ""]
    journal.write_text("\n".join(lignes), encoding="utf-8")
    sortie = subprocess.run(["awk", awk, str(journal)], capture_output=True, text=True, check=True).stdout.splitlines()
    assert sortie[0] == "TASK [role : tâche 0]" and sortie[1].startswith("fatal: [tour]")
    assert sum(1 for x in sortie if x.startswith("TASK [")) == 3
    assert sum(1 for x in sortie if x.startswith("fatal:")) == 5
    assert all(len(x) <= 300 for x in sortie) and not any("RETRYING" in x for x in sortie)


def test_preuve_docker_data_root_hors_du_montage():
    defauts = _yaml("roles/docker_data_root/defaults/main.yml")
    assert defauts["docker_data_root_preuve"] == "/var/lib/empire-ia/docker_data_root.txt"
