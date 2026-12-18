#!/usr/bin/env python3
"""Essai CI de l'unité empire-gitops-tour.service (les deux variantes : contrôleur et ancienne).

18/12 02:02 ET : la tour sortait en code 127 en 2 s à chaque minute. Cause : dans l'ExecStart du contrôleur, le script
`sh -c` reçoit 4 arguments à lui ($0 dépôt, $1 clone, $2 repère, $3 journal) puis la commande ; « shift 4 » retirait
aussi /usr/bin/flock, donc `exec -w 3600 ...` = commande introuvable. Cet essai rend le gabarit avec Jinja2, joue chaque
ExecStart avec /bin/sh (git remplacé par un faux qui ne répond rien, flock par un faux qui note ses arguments) et refuse
le commit si la commande lancée n'est pas flock suivi de ansible-pull.
Usage : python3 ci/unite_tour_essai.py   (imprime UNITE_TOUR_OK, code 1 sinon)
"""
import os
import re
import shlex
import stat
import subprocess
import sys
import tempfile

import jinja2
import yaml

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GABARIT = "roles/ansible_pull_tour/templates/empire-gitops-tour.service.j2"
DEFAUTS = "roles/ansible_pull_tour/defaults/main.yml"


def contexte(controleur):
    env = jinja2.Environment(undefined=jinja2.ChainableUndefined)
    env.filters["bool"] = bool  # filtre d'Ansible, seul utilisé par le gabarit
    base = {"ansible_facts": {"env": {"HOME": "/home/essai"}}, "utilisateur": "godadmin",
            "gitops_controleur_relais_min": 100, "gitops_controleur_repere": "/home/godadmin/.cache/repere"}
    with open(os.path.join(RACINE, DEFAUTS), encoding="utf-8") as f:
        defauts = yaml.safe_load(f)
    for _ in range(3):  # les défauts se citent entre eux
        defauts = {k: (env.from_string(v).render(**base, **defauts) if isinstance(v, str) else v)
                   for k, v in defauts.items()}
    defauts["ansible_pull_tour_controleur"] = controleur
    return env, {**base, **defauts}


def execstarts(texte):
    lignes, cour = [], None
    for l in texte.splitlines():
        if cour is not None:
            cour += " " + l.strip().rstrip("\\")
            if not l.rstrip().endswith("\\"):
                lignes.append(cour)
                cour = None
        elif l.startswith("ExecStart="):
            cour = l[len("ExecStart="):].rstrip().rstrip("\\")
            if not l.rstrip().endswith("\\"):
                lignes.append(cour)
                cour = None
    return lignes


def jouer(ligne, tmp, meme_commit=False, echec_age=None):
    """meme_commit : le faux git rend le même commit pour GitHub et le clone. echec_age : âge en minutes du repère
    d'échec (None = absent). Rend (faute, flock_lancé)."""
    ligne = ligne.replace("$$", "$").replace("%h", "/home/essai").replace("%n", "empire-gitops-tour.service")
    ligne = ligne.replace("/home/essai", tmp)  # aussi les chemins écrits dans le script (repère d'échec)
    args = shlex.split(ligne)
    if args[:2] != ["/bin/sh", "-c"]:
        return "ExecStart ne commence pas par /bin/sh -c"
    note = os.path.join(tmp, "flock.argv")
    faux_flock = os.path.join(tmp, "flock")
    with open(faux_flock, "w") as f:
        f.write('#!/bin/sh\nprintf "%s\\n" "$@" > "' + note + '"\n')
    faux_git = os.path.join(tmp, "git")
    with open(faux_git, "w") as f:
        f.write('#!/bin/sh\n[ "$1" = ls-remote ] && printf "abc123\\trefs/heads/valide\\n" || echo abc123\n'
                if meme_commit else "#!/bin/sh\nexit 0\n")
    for p in (faux_flock, faux_git):
        os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
    args = [faux_flock if a == "/usr/bin/flock" else a for a in args]
    # Repère, journal et clone sous le dossier d'essai (rien n'est écrit dans /home).
    args = [re.sub(r"^/home/essai", tmp, a) for a in args]
    if os.path.exists(note):
        os.remove(note)
    repere = os.path.join(tmp, ".cache", "empire-gitops-tour.echec")
    if echec_age is not None:
        open(repere, "w").close()
        os.utime(repere, (0, os.path.getmtime(repere) - 60 * echec_age))
    r = subprocess.run(args, env={"PATH": tmp + ":/usr/bin:/bin"}, capture_output=True, text=True, timeout=30)
    if meme_commit:
        return None, os.path.exists(note), r.returncode
    if r.returncode == 127 or not os.path.exists(note):
        return "code %d, flock jamais lancé (la commande après les arguments du script est mal décalée)" % r.returncode
    vu = open(note).read().split("\n")
    if vu[:2] != ["-w", "3600"] or not any(a.endswith("/bin/ansible-pull") for a in vu):
        return "flock lancé avec %r au lieu de -w 3600 ... ansible-pull" % vu[:4]
    return None


def main():
    fautes = []
    with open(os.path.join(RACINE, GABARIT), encoding="utf-8") as f:
        source = f.read()
    for controleur in (True, False):
        env, ctx = contexte(controleur)
        rendu = env.from_string(source).render(**ctx)
        lignes = execstarts(rendu)
        if len(lignes) != 1:
            fautes.append("variante contrôleur=%s : %d ExecStart au lieu de 1" % (controleur, len(lignes)))
            continue
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, ".cache"), exist_ok=True)
            faute = jouer(lignes[0], tmp)
        if faute:
            fautes.append("variante contrôleur=%s : %s" % (controleur, faute))
        if not controleur:
            continue
        # Même commit : rien à faire (75), sauf un passage raté il y a plus de 10 min, rejoué (18/12, PR 120).
        for age, attendu in ((None, False), (2, False), (15, True)):
            with tempfile.TemporaryDirectory() as tmp:
                os.makedirs(os.path.join(tmp, ".cache"), exist_ok=True)
                _, lance, code = jouer(lignes[0], tmp, meme_commit=True, echec_age=age)
            if lance != attendu or (not attendu and code != 75):
                fautes.append("même commit, repère d'échec %s : passage %s (code %d), attendu %s" % (
                    "absent" if age is None else "de %d min" % age, "lancé" if lance else "pas lancé", code,
                    "lancé" if attendu else "sortie 75"))
    for f in fautes:
        print("::error title=unité de la tour::" + f)
    if fautes:
        return 1
    print("UNITE_TOUR_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
