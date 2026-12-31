#!/usr/bin/env python3
"""Quels rôles de ce play un commit vert touche-t-il ? (passage rapide d'ansible-pull, taches/passage_debut.yml)

Ocyan 17/12 21:53Z : « qu'est-ce qui fait que rien ne passe à l'acte? ». Mesure du 17/12 (etat/delais.txt) : de « valide »
à appliqué, 650 à 1000 s par commit, parce qu'un play était rejoué en entier dès qu'un seul de ses rôles changeait (le
play du lot 9b compte 13 rôles, dont une tâche de 122 s), et rejoué encore à chaque passage tant qu'un module y avait
échoué. Ce script descend au niveau du rôle : il ne garde que les rôles du play que le commit touche, plus ceux qui ont
échoué au passage précédent. Le passage complet (30 min après le précédent) ne passe jamais par ici : il rejoue tout.

Usage : roles_a_jouer.py <clone> <dernier commit appliqué par ce play> --play <nom du play> [--echec r1,r2] [rôles...]
Sortie, une ligne par nom :
  <rôle>        seulement ces rôles du play
  (rien)        rien que ce play lit n'a changé, il est sauté

Ocyan 18/12 07:53Z : « Plus de relecture de tous les modules. C'est terminé » (docs/RAPPELS.md [R-06]). Ce script ne
répond donc plus jamais TOUT : un changement lu seulement par l'en-tête d'un play, par taches/, l'inventaire,
ansible.cfg ou requirements.yml ne rejoue aucun rôle (il est noté sur la sortie d'erreur, « EN-TÊTE »). Seuls les rôles
que le commit touche, et ceux tombés au passage précédent, sont joués. --depart <commit> : commit de référence ; un
dernier commit inconnu, absent ou plus ancien que lui est remplacé par lui. Un doute (Git en échec) = seuls les rôles
tombés au passage précédent sont rejoués, jamais tout le play.
"""
import fnmatch
import os
import re
import subprocess
import sys

IGNORES = ("CHANGEMENTS.md", "README.md", "AGENTS.md", "CLAUDE.md", "renovate.json")
# tests/ : pytest de la CI. docs/erreurs_connues/ : lu par la CI et les sessions, jamais par un rôle. 14 rôles le citent en
# commentaire et étaient tous rejoués dès qu'une fiche changeait (30/12, #876 : 15 rôles pour #922, qui en touchait un).
IGNORES_DOSSIERS = (".github/", "ci/", "molecule/", "policy/", "changements.d/", "tests/", "docs/erreurs_connues/")
TOUT_FICHIERS = ("ansible.cfg", "requirements.yml")
TOUT_DOSSIERS = ("taches/", "inventory/")
VARIABLES = ("group_vars/", "host_vars/")
MOT = r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])"
# Dossier des jobs Nomad : un rôle n'est rejoué que s'il lit le job qui change (30/12, #876 : 650 s pour #928, 356 s
# pour #943). Écrit en deux morceaux : ce script vit dans un rôle, il ne doit pas passer pour un lecteur du dossier.
DOSSIER_JOBS = "nomad/" + "jobs/"
JOB_NOMME = re.compile(r"(?<![A-Za-z0-9_.-])(?<!/v1/var/)" + DOSSIER_JOBS + r"((?:\{\{.*?\}\}|[A-Za-z0-9_.*?-])*)")


def git(d, *a):
    r = subprocess.run(["git", "-C", d] + list(a), capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    return r.stdout


def montre(d, rev, f):
    r = subprocess.run(["git", "-C", d, "show", "%s:%s" % (rev, f)], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def texte_dossier(d, dossier):
    morceaux = []
    for racine, _, fichiers in os.walk(os.path.join(d, dossier)):
        for n in fichiers:
            try:
                with open(os.path.join(racine, n), encoding="utf-8") as fh:
                    morceaux.append(fh.read())
            except (UnicodeDecodeError, OSError):
                continue
    return "\n".join(morceaux)


def nomme(texte, mot):
    return re.search(MOT % re.escape(mot), texte) is not None


def lit_job(texte, f):
    """Le texte d'un rôle lit-il ce fichier de job ? Oui : son nom, un motif qui le couvre, ou le dossier seul.

    Non : un commentaire, le motif d'un autre job, une variable Nomad (même chemin, mais sans .hcl après le {{ }})."""
    for ligne in texte.splitlines():
        if ligne.lstrip().startswith("#"):
            continue
        for nom in JOB_NOMME.findall(re.sub(r"\s#\s.*$", "", ligne)):
            motif = re.sub(r"\{\{.*?\}\}", "*", nom)
            if "{{" in nom and ".hcl" not in motif:
                continue
            if not motif or fnmatch.fnmatch(f[len(DOSSIER_JOBS):], motif):
                return True
    return False


def sections_plays(lignes):
    """Numéro de ligne (1..n) -> nom du play de site.yml qui la contient ('' avant le premier play)."""
    noms, courant = [""], ""
    for l in lignes:
        m = re.match(r"^- name:\s*(.+?)\s*$", l)
        if m:
            courant = m.group(1).strip("'\"")
        noms.append(courant)
    return noms


def morceaux_site(d, p):
    """Morceaux changés de site.yml : (ligne dans le nouveau fichier, lignes changées sans commentaires ni vides)."""
    sortie, courant = [], None
    for l in git(d, "diff", "-U0", p, "HEAD", "--", "site.yml").splitlines():
        m = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", l)
        if m:
            courant = [int(m.group(1)), []]
            sortie.append(courant)
        elif courant is not None and l[:1] in "+-" and not l.startswith(("+++", "---")):
            t = l[1:].strip()
            if t and not t.startswith("#"):
                courant[1].append(t)
    return [c for c in sortie if c[1]]


def cles_changees(d, p, f):
    import yaml  # PyYAML, celui d'Ansible (lancé par ansible_playbook_python)
    a = yaml.safe_load(montre(d, p, f)) or {}
    b = yaml.safe_load(montre(d, "HEAD", f)) or {}
    if not isinstance(a, dict) or not isinstance(b, dict):
        raise ValueError(f)
    return {k for k in set(a) | set(b) if a.get(k) != b.get(k)}


# Réponse quand un changement est lu par les tâches propres d'un play (tasks:) : ces tâches jouent, aucun rôle n'est
# rejoué (ce n'est le nom d'aucun rôle, donc passage_saute garde tous les rôles du play). 18/12 : le play « Jobs Nomad »,
# sans rôle, était sauté à chaque commit et n'a jamais soumis le job prefect-worker.
MARQUE_TACHES = "TACHES_DU_PLAY"

# Un play qui importe des tâches (import_tasks:/include_tasks:) lit ce que ces tâches lisent. Les tâches d'un jeton de
# canari lisent le script de la sonde (lookup('file', playbook_dir ~ '/roles/verite/files/<x>_canari.py')) et le
# rangent dans une variable Nomad que seul le job lit. Sans ce lien, un commit qui ne touchait QUE le script ne rejouait
# pas le play « Jobs Nomad » : la variable restait périmée, le job tournait l'ancien script (faux « déployé », 31/12).
# passage_debut/passage_fin sont le harnais du passage (ils LANCENT roles_a_jouer.py), jamais une lecture propre d'un
# play : exclus, sinon tout play dépendrait de ce fichier-ci.
IMPORTS_HARNAIS = ("taches/passage_debut.yml", "taches/passage_fin.yml")
IMPORTE = re.compile(r"(?:ansible\.builtin\.)?(?:import|include)_tasks:\s*['\"]?([^\s'\"]+)")


def taches_importees(d, lignes_site, section, play):
    """Texte (sans commentaires) des fichiers de tâches qu'importe le corps de ce play, hors harnais de passage."""
    morceaux = []
    for i, l in enumerate(lignes_site, 1):
        if section[i] != play or l.lstrip().startswith("#"):
            continue
        m = IMPORTE.search(l)
        if not m or m.group(1) in IMPORTS_HARNAIS:
            continue
        chemin = os.path.join(d, m.group(1))
        if not os.path.isfile(chemin):
            continue
        with open(chemin, encoding="utf-8") as fh:
            morceaux += [re.sub(r"\s+#\s.*$", "", t.rstrip("\n")) for t in fh if not t.lstrip().startswith("#")]
    return "\n".join(morceaux)


def roles_a_jouer(d, p, play, roles, echec=()):
    git(d, "cat-file", "-e", p + "^{commit}")
    changes = [f for f in git(d, "diff", "--name-only", p, "HEAD").splitlines() if f]
    roles = list(dict.fromkeys(roles))
    tous_roles = set(os.listdir(os.path.join(d, "roles"))) if os.path.isdir(os.path.join(d, "roles")) else set()
    tous_roles |= {f.split("/")[1] for f in changes if f.startswith("roles/") and f.count("/") >= 2}
    site = open(os.path.join(d, "site.yml"), encoding="utf-8").read() if os.path.exists(os.path.join(d, "site.yml")) else ""
    lignes_site = site.splitlines()
    section = sections_plays(lignes_site)
    # Texte du play sans commentaires : « règles Sloth (slo/*.yaml) » dans un commentaire ne fait rien lire au play.
    texte_play = "\n".join(re.sub(r"\s+#\s.*$", "", l) for i, l in enumerate(lignes_site, 1)
                           if section[i] == play and not l.lstrip().startswith("#"))
    # Un play lit aussi ce que lisent les tâches qu'il importe (jeton de canari : le script de la sonde).
    texte_taches = taches_importees(d, lignes_site, section, play)
    textes = {r: texte_dossier(d, "roles/" + r) for r in roles}
    vars_txt = texte_dossier(d, "group_vars") + "\n" + texte_dossier(d, "host_vars")
    touches, tout = set(r for r in echec if r in roles), False

    def chemin_lu(f):
        """Autre chemin (docs/, slo/, nomad/...) : rôles du play qui le nomment, ou TOUT si ce play le nomme."""
        nonlocal tout
        candidats = [f]
        q = f
        while "/" in q:
            q = q.rsplit("/", 1)[0]
            if q in ("docs", "nomad"):  # « nomad/ » seul : adresse releases.hashicorp.com/nomad/{{ }}, pas un dossier lu
                break
            candidats.append(q + "/")
        for c in candidats:
            motif = re.compile(r"(?<![A-Za-z0-9_.-])" + re.escape(c))  # « empire-outils/ » ne nomme pas outils/
            if motif.search(texte_play):
                tout = True
            for r in roles:
                if lit_job(textes[r], f) if c.startswith(DOSSIER_JOBS) else motif.search(textes[r]):
                    touches.add(r)

    for f in changes:
        if f in IGNORES or f.startswith(IGNORES_DOSSIERS):
            continue
        if f in TOUT_FICHIERS or f.startswith(TOUT_DOSSIERS):
            tout = True
        elif f == "site.yml":
            for debut, changees in morceaux_site(d, p):
                n = min(max(debut, 1), len(lignes_site)) if lignes_site else 0
                if section[n] != play:
                    continue  # morceau d'un autre play
                mots = set(re.findall(r"[A-Za-z0-9_.]+", " ".join(changees)))
                nommes = mots & tous_roles
                if nommes:
                    touches |= nommes & set(roles)
                else:
                    tout = True  # en-tête du play, variables, pre_tasks... : tout le play
        elif f.startswith(VARIABLES):
            cles = cles_changees(d, p, f)
            # Une variable peut en lire une autre ({{ a }}) : on suit la chaîne dans group_vars et host_vars.
            for _ in range(5):
                plus = {k for k in re.findall(r"^([A-Za-z_][A-Za-z0-9_]*):", vars_txt, re.M)
                        if k not in cles and any(nomme(valeur(vars_txt, k), c) for c in cles)}
                if not plus:
                    break
                cles |= plus
            for c in cles:
                # Une clé qui porte le nom d'un rôle (tunnels_autossh) est lue par ce rôle, pas par tout le play.
                if c not in tous_roles and nomme(texte_play, c):
                    tout = True
                for r in roles:
                    if nomme(textes[r], c):
                        touches.add(r)
        elif f.startswith("roles/"):
            r = f.split("/")[1]
            if r in roles:
                touches.add(r)
            # 19/12 (Ocyan 03:26Z, [F-26]) : un rôle lit le fichier d'un autre rôle par son chemin (plafonds de CPU de
            # roles/eau/defaults/main.yml lus par les rôles nomad et portable_windows) : il est rejoué quand ce fichier
            # change, sinon sa copie resterait à l'ancienne valeur. Chemin entier seulement, jamais « roles/ » seul.
            motif = re.compile(r"(?<![A-Za-z0-9_./-])" + re.escape(f) + r"(?![A-Za-z0-9_./-])")
            for r2 in roles:
                if r2 != r and motif.search(textes[r2]):
                    touches.add(r2)
            # Fichier d'un rôle (script d'une sonde) que lisent les tâches importées par le corps de ce play : les
            # tâches propres du play jouent (MARQUE_TACHES) pour re-poser sa variable Nomad. Sans ça, toucher le seul
            # script ne re-posait pas la variable et le job tournait l'ancien script (faux « déployé », 31/12). Le « / »
            # optionnel capte le chemin tel qu'écrit, précédé de playbook_dir (… ~ '/roles/… » ou « }}/roles/… »).
            if re.search(r"(?<![A-Za-z0-9_.-])/?" + re.escape(f) + r"(?![A-Za-z0-9_./-])", texte_taches):
                tout = True
        else:
            chemin_lu(f)
    if tout:
        print("EN-TÊTE : changement lu par le play %r hors de ses rôles, aucun rôle rejoué pour lui" % play, file=sys.stderr)
    sortie = [r for r in roles if r in touches]
    if tout and re.search(r"^  tasks:", texte_play, re.M):
        sortie.append(MARQUE_TACHES)
    return sortie


def connu(d, rev):
    return bool(rev) and subprocess.run(["git", "-C", d, "cat-file", "-e", rev + "^{commit}"],
                                        capture_output=True).returncode == 0


def depart_ou_dernier(d, p, depart):
    """Le dernier commit appliqué, sauf s'il est absent, inconnu ou plus ancien que le commit de référence.

    18/12 : ansible-pull clone sans historique (profondeur 1, sans --full). La référence n'existait pas dans le clone de
    la tour : Git échouait, le « doute » ne rejouait que les rôles tombés, donc rien, et les passages sortaient à 0 sans
    rien poser (PR 111, 112, 118, 119 jamais appliquées). Référence absente du clone = le dernier commit appliqué, que le
    clone a bien (il l'a tiré au passage précédent) ; Git ne voit pas le lien entre les deux = idem."""
    if not depart:
        return p
    if est_court(d) and not (connu(d, p) and connu(d, depart)):
        # Le dépôt est petit (16 Mo) : on récupère l'historique une fois, puis --full le garde (units ansible-pull).
        subprocess.run(["git", "-C", d, "fetch", "-q", "--unshallow"], capture_output=True, timeout=300)
    if not connu(d, p):
        return depart
    if not connu(d, depart):
        return p
    r = subprocess.run(["git", "-C", d, "merge-base", "--is-ancestor", depart, p], capture_output=True)
    return depart if r.returncode == 1 and not est_court(d) else p


def est_court(d):
    r = subprocess.run(["git", "-C", d, "rev-parse", "--is-shallow-repository"], capture_output=True, text=True)
    return r.stdout.strip() == "true"


def valeur(vars_txt, k):
    """Texte de la valeur de la clé k (ses lignes jusqu'à la clé suivante), pour suivre {{ k }} -> autre clé."""
    m = re.search(r"^%s:(.*?)(?=^[A-Za-z_][A-Za-z0-9_]*:|\Z)" % re.escape(k), vars_txt, re.M | re.S)
    return m.group(1) if m else ""


def tester():
    import tempfile
    ko = []
    d = tempfile.mkdtemp()
    g = lambda *a: subprocess.run(["git", "-C", d] + list(a), capture_output=True, text=True, check=True).stdout  # noqa: E731

    def ecrire(f, t):
        os.makedirs(os.path.dirname(os.path.join(d, f)) or d, exist_ok=True)
        with open(os.path.join(d, f), "w", encoding="utf-8") as fh:
            fh.write(t)

    g("init", "-q")
    g("config", "user.email", "essai@local")
    g("config", "user.name", "essai")
    ecrire("roles/ra/tasks/main.yml", 'src: "{{ playbook_dir }}/slo/"\nx: "{{ var_a }}"\n')
    ecrire("roles/rb/tasks/main.yml", "- debug: msg={{ var_b }}\n")
    ecrire("roles/rc/tasks/main.yml", "- debug: msg=rc\n")
    ecrire("roles/rc/defaults/main.yml", "plafonds: {a: 1}\n")
    ecrire("roles/ra/defaults/main.yml", "# plafonds lus dans roles/rc/defaults/main.yml\np: 1\n")
    ecrire("group_vars/all.yml", 'var_a: 1\nvar_b: 2\nvar_c: "{{ var_b }}"\nvar_p: 3\n')
    ecrire("docs/LU.md", "x\n")
    ecrire("slo/a.yaml", "x\n")
    ecrire("CHANGEMENTS.md", "x\n")
    ecrire("outils/o.py", "x\n")
    ecrire("roles/rb/defaults/main.yml", 'cache: "{{ h }}/empire-outils/x"\nrb: []\n# vu dans tests/agent/a.py\n')
    ecrire("tests/test_x.py", "x\n")
    ecrire("taches/t.yml", "x\n")
    ecrire("site.yml", "---\n- name: Play un\n  # règles (slo/*.yaml)\n  hosts: vps\n  vars: {p: '{{ var_p }}'}\n  roles:\n    - role: ra\n"
                       "      tags: [ra]\n    - role: rb\n      tags: [rb]\n\n- name: Play deux\n  hosts: tour\n"
                       "  roles:\n    - role: rc\n\n- name: Play trois\n  hosts: vps\n  tasks:\n"
                       "    - command: nomad job run {{ playbook_dir }}/nomad/jobs/j.nomad.hcl\n")
    ecrire("nomad/jobs/j.nomad.hcl", "x\n")
    g("add", "-A")
    g("commit", "-qm", "c0")
    c0 = g("rev-parse", "HEAD").strip()

    def cas(nom, modif, attendu, echec=()):
        modif()
        g("commit", "-qam", nom)
        obtenu = roles_a_jouer(d, c0, "Play un", ["ra", "rb"], echec)
        if obtenu != attendu:
            ko.append("%s : attendu %s, obtenu %s" % (nom, attendu, obtenu))
        g("reset", "-q", "--hard", c0)

    def ajoute(f, t):
        return lambda: open(os.path.join(d, f), "a", encoding="utf-8").write(t)

    def remplace(f, a, b):
        def fn():
            t = open(os.path.join(d, f), encoding="utf-8").read()
            ecrire(f, t.replace(a, b))
        return fn

    cas("journal seul", ajoute("CHANGEMENTS.md", "y\n"), [])
    cas("rôle ra seul", ajoute("roles/ra/tasks/main.yml", "y\n"), ["ra"])
    cas("rôle d'un autre play", ajoute("roles/rc/tasks/main.yml", "y\n"), [])
    # 19/12 : un rôle qui lit le fichier d'un autre rôle par son chemin (plafonds de roles/eau/defaults/main.yml).
    cas("fichier d'un autre rôle lu par ra", ajoute("roles/rc/defaults/main.yml", "y\n"), ["ra"])
    cas("chemin lu par ra", ajoute("slo/a.yaml", "y\n"), ["ra"])
    cas("document lu par personne", ajoute("docs/LU.md", "y\n"), [])
    cas("variable lue par rb seulement", remplace("group_vars/all.yml", "var_b: 2", "var_b: 5"), ["rb"])
    cas("variable lue par le play", remplace("group_vars/all.yml", "var_p: 3", "var_p: 4"), [])
    cas("chemin voisin d'un nom (empire-outils/)", ajoute("outils/o.py", "y\n"), [])
    cas("clé au nom d'un rôle", lambda: ecrire("group_vars/all.yml", open(os.path.join(d, "group_vars/all.yml")).read()
                                                 + "rb: [1]\n"), ["rb"])
    cas("tâches communes", ajoute("taches/t.yml", "y\n"), [])
    # 18/12 : un rôle qui cite « tests/... » dans un commentaire était rejoué pour chaque nouveau test pytest.
    cas("test pytest seul (CI)", ajoute("tests/test_x.py", "y\n"), [])
    cas("site.yml, ligne de rb", remplace("site.yml", "tags: [rb]", "tags: [rb, b]"), ["rb"])
    cas("site.yml, en-tête du play", remplace("site.yml", "hosts: vps", "hosts: vps:tour"), [])
    cas("site.yml, autre play", remplace("site.yml", "hosts: tour", "hosts: tour2"), [])
    cas("site.yml, commentaire", remplace("site.yml", "  roles:\n    - role: ra", "  # note\n  roles:\n    - role: ra"), [])
    cas("échec précédent rejoué", ajoute("CHANGEMENTS.md", "y\n"), ["rb"], echec=("rb", "zz"))
    # 18/12 18:40 ET : le play « Jobs Nomad » n'a que des tâches (aucun rôle). Un job changé dans nomad/jobs donnait une
    # réponse vide, donc le play était sauté : le job prefect-worker n'a jamais été soumis. Un changement lu par les
    # tâches propres d'un play fait jouer ces tâches (marqueur TACHES_DU_PLAY), jamais ses rôles.
    ajoute("nomad/jobs/j.nomad.hcl", "y\n")()
    g("commit", "-qam", "job")
    for nom_play, roles_play, attendu in (("Play trois", [], [MARQUE_TACHES]), ("Play deux", ["rc"], [])):
        obtenu = roles_a_jouer(d, c0, nom_play, roles_play)
        if obtenu != attendu:
            ko.append("tâches propres (%s) : attendu %s, obtenu %s" % (nom_play, attendu, obtenu))
    g("reset", "-q", "--hard", c0)
    cas("en-tête d'un play à rôles sans tâches propres", remplace("site.yml", "hosts: vps\n  vars", "hosts: vps:tour\n  vars"), [])
    # Commit inconnu sans référence : seuls les rôles tombés au passage précédent, jamais tout le play.
    r = subprocess.run([sys.executable, os.path.abspath(__file__), d, "0" * 40, "--play", "Play un", "--echec", "rb",
                        "ra", "rb"], capture_output=True, text=True)
    if r.returncode != 0 or r.stdout.split() != ["rb"]:
        ko.append("commit inconnu : attendu rb seul, obtenu %r (code %d)" % (r.stdout, r.returncode))
    # Commit inconnu ou absent avec référence : la référence remplace le dernier commit.
    ecrire("roles/rb/tasks/main.yml", "- debug: msg=b2\n")
    g("commit", "-qam", "c1")
    c1 = g("rev-parse", "HEAD").strip()
    ajoute("roles/ra/tasks/main.yml", "z\n")()
    g("commit", "-qam", "c2")
    for dernier in ("0" * 40, "", c0):
        r = subprocess.run([sys.executable, os.path.abspath(__file__), d, dernier, "--depart", c1, "--play", "Play un",
                            "ra", "rb"], capture_output=True, text=True)
        if r.returncode != 0 or r.stdout.split() != ["ra"]:
            ko.append("référence (dernier %r) : attendu ra seul, obtenu %r" % (dernier[:7], r.stdout))
    # Clone sans historique (ansible-pull, profondeur 1) : référence absente, dernier commit présent = le dernier commit.
    court = d + "-court"
    subprocess.run(["rm", "-rf", "--", court], check=False)
    subprocess.run(["git", "clone", "-q", "--depth", "1", "file://" + d, court], capture_output=True)
    subprocess.run(["git", "-C", court, "fetch", "-q", "--depth", "1", "origin", c1], capture_output=True)
    ajoute("roles/rb/tasks/main.yml", "w\n")()
    g("commit", "-qam", "c2b")
    subprocess.run(["git", "-C", court, "fetch", "-q", "--depth", "1", "origin", "HEAD"], capture_output=True)
    subprocess.run(["git", "-C", court, "checkout", "-q", "FETCH_HEAD"], capture_output=True)
    if not est_court(court) or connu(court, c0) or not connu(court, c1):
        ko.append("préparation du clone court")
    r = subprocess.run([sys.executable, os.path.abspath(__file__), court, c1, "--depart", c0, "--play", "Play un",
                        "ra", "rb"], capture_output=True, text=True)
    if r.returncode != 0 or r.stdout.split() != ["ra", "rb"] or "DOUTE" in r.stderr:
        ko.append("clone court : attendu ra rb sans doute, obtenu %r %r" % (r.stdout, r.stderr[-200:]))
    subprocess.run(["rm", "-rf", "--", court], check=False)
    # Jamais TOUT, quel que soit le changement (Ocyan 18/12 07:53Z).
    g("reset", "-q", "--hard", c0)
    for f in ("taches/t.yml", "site.yml", "group_vars/all.yml"):
        ajoute(f, "\n# x\nzz: 1\n" if f != "site.yml" else "\n")()
    g("commit", "-qam", "c3")
    if "TOUT" in roles_a_jouer(d, c0, "Play un", ["ra", "rb"]):
        ko.append("TOUT répondu")
    subprocess.run(["rm", "-rf", "--", d], check=False)
    if ko:
        print("ÉCHEC : " + " ; ".join(ko))
        return 1
    print("ROLES_A_JOUER_OK")
    return 0


def principal(argv):
    if argv == ["--tester"]:
        return tester()
    d, p, reste = argv[0], argv[1], argv[2:]
    play, echec, roles, depart = "", [], [], ""
    i = 0
    while i < len(reste):
        if reste[i] == "--play":
            play, i = reste[i + 1], i + 2
        elif reste[i] == "--depart":
            depart, i = reste[i + 1].strip(), i + 2
        elif reste[i] == "--echec":
            echec, i = [e for e in reste[i + 1].split(",") if e], i + 2
        else:
            roles.append(reste[i])
            i += 1
    try:
        sortie = roles_a_jouer(d, depart_ou_dernier(d, p.strip(), depart), play, roles, echec)
    except Exception as e:  # noqa: BLE001 - un doute = seuls les rôles tombés au passage précédent
        print("DOUTE : %s" % e, file=sys.stderr)
        sortie = [r for r in dict.fromkeys(roles) if r in echec]
    for n in sortie:
        print(n)
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
