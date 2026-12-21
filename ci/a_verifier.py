#!/usr/bin/env python3
"""Ce que la barrière 1 vérifie : seulement les fichiers changés et ce qui en dépend directement.

Ocyan 20/12 18:39Z : « Je veux plus de module qui revérifie l'intégralité à chaque fois. À partir de maintenant, le
module se revérifie lui-même une seule fois et c'est terminé. » (docs/RAPPELS.md [R-28]).

Entrées (variables d'environnement, posées par .github/workflows/barrieres.yml) :
  TOUCHES  fichier qui liste les chemins changés, un par ligne ; absent = tout (usage local, comme avant)
  COMPLET  « true » = grosse vérification (étiquette « chapitre » ou lancement manuel « complet »)
  BASE     commit de base de la PR ou du push, pour comparer les fiches de docs/SLO_MODULES.json
Changer la barrière elle-même (ce fichier, ci/verifs.sh, barrieres.yml) rejoue toutes ses vérifications : c'est ce
module qui se vérifie lui-même.

  a_verifier.py doit MOTIF...                code 0 si une vérification de ces fichiers doit jouer
  a_verifier.py cibles CIBLE... [-- REGLE...] fichiers à vérifier : les CIBLE changées, ou toutes si une REGLE
                                              (politique, outil) a changé
  a_verifier.py roles CIBLE... [-- REGLE...]  noms des rôles touchés, « * » pour tous
  a_verifier.py contient REGEX               code 0 si un fichier changé contient ce texte
  a_verifier.py fiches SORTIE                fiches nouvelles ou changées de docs/SLO_MODULES.json (toutes si la
                                              politique du registre change)
  a_verifier.py promtool                     plan de promtool : règles à rendre et tests à jouer (lignes VAR=valeur)
"""
import fnmatch
import glob
import json
import os
import re
import subprocess
import sys

import yaml

SOI = ("ci/verifs.sh", "ci/a_verifier.py", ".github/workflows/barrieres.yml")
TESTS_PROM = "outils/tests_prometheus/*.yml"
VERITE = "roles/verite/templates/regles_verite.yml.j2"
NIVEAUX = ("roles/verite/templates/regles_niveaux.yml.j2", "docs/SLO_MODULES.json")
SLOTH_VERSION = "roles/verite/defaults/main.yml"


def touches():
    f = os.environ.get("TOUCHES")
    if not f:
        return None
    with open(f, encoding="utf-8") as h:
        return [l.strip() for l in h if l.strip()]


def tout(t):
    return t is None or os.environ.get("COMPLET") == "true" or any(x in SOI for x in t)


def correspond(f, motifs):
    return any(fnmatch.fnmatchcase(f, m) for m in motifs)


def doit(motifs, t):
    return tout(t) or any(correspond(f, motifs) for f in t)


def cibles(cibles_m, regles_m, t):
    if tout(t) or any(correspond(f, regles_m) for f in t):
        return sorted({f for m in cibles_m for f in glob.glob(m) if os.path.isfile(f)})
    return sorted({f for f in t if correspond(f, cibles_m) and os.path.isfile(f)})


def roles(cibles_m, regles_m, t):
    if tout(t) or any(correspond(f, regles_m) for f in t):
        return ["*"]
    return sorted({f.split("/")[1] for f in t if correspond(f, cibles_m) and f.startswith("roles/") and f.count("/") > 1})


def contient(motif, t):
    if tout(t):
        return True
    r = re.compile(motif)
    for f in t:
        try:
            with open(f, encoding="utf-8") as h:
                if r.search(h.read()):
                    return True
        except (OSError, UnicodeDecodeError):
            continue
    return False


def fiches(t, base):
    with open("docs/SLO_MODULES.json", encoding="utf-8") as h:
        neuf = json.load(h)
    if tout(t) or any(correspond(f, ["policy/registre/*"]) for f in t) or not base:
        return neuf
    r = subprocess.run(["git", "show", "%s:docs/SLO_MODULES.json" % base], capture_output=True, text=True)
    if r.returncode != 0:
        return neuf  # fichier nouveau ou base illisible : toutes les fiches sont neuves
    vieux = {json.dumps(m, sort_keys=True) for m in json.loads(r.stdout)["modules"]}
    return dict(neuf, modules=[m for m in neuf["modules"] if json.dumps(m, sort_keys=True) not in vieux])


def _sortie_de(source):
    """Fichier de règles rendu (lu par les tests promtool) depuis un fichier source du dépôt."""
    if source == VERITE:
        return "/tmp/regles_verite.yml"
    if source in NIVEAUX:
        return "/tmp/regles_niveaux.yml"
    if fnmatch.fnmatchcase(source, "slo/*.yaml"):
        return "/tmp/regles_sloth/" + os.path.basename(source)
    return None


def _sloth_change():
    """Vrai si sloth_version diffère entre la base (BASE, sinon HEAD^1) et la tête ; vrai aussi en cas de doute."""
    base = os.environ.get("BASE") or "HEAD^1"
    try:
        avant = subprocess.run(["git", "show", "%s:%s" % (base, SLOTH_VERSION)], capture_output=True, text=True,
                               check=True).stdout
        with open(SLOTH_VERSION, encoding="utf-8") as h:
            apres = h.read()
        return (yaml.safe_load(avant) or {}).get("sloth_version") != (yaml.safe_load(apres) or {}).get("sloth_version")
    except Exception:
        return True


def plan_promtool(t):
    tous_slo = sorted(glob.glob("slo/*.yaml"))
    tests = sorted(glob.glob(TESTS_PROM))
    if tout(t):
        return True, True, tous_slo, tests
    rendus = set()
    for f in t:
        if f == SLOTH_VERSION:
            # [R-28] incident 20/12 : ce fichier change souvent (listes de modules) ; tous les SLO ne sont rendus que
            # si la valeur sloth_version elle-même change (8 min de promtool sur la PR 647 pour une liste de métriques).
            if _sloth_change():
                rendus |= {_sortie_de(s) for s in tous_slo}
        elif os.path.isfile(f) and _sortie_de(f):
            rendus.add(_sortie_de(f))
    choisis, a_rendre = [], set(rendus)
    for test in tests:
        with open(test, encoding="utf-8") as h:
            besoins = set((yaml.safe_load(h) or {}).get("rule_files") or [])
        if test in t or besoins & rendus:  # seulement les règles changées, pas celles rendues pour un test
            choisis.append(test)
            a_rendre |= besoins
    slo = [s for s in tous_slo if _sortie_de(s) in a_rendre]
    return "/tmp/regles_verite.yml" in a_rendre, "/tmp/regles_niveaux.yml" in a_rendre, slo, choisis


def _motifs(args):
    if "--" in args:
        i = args.index("--")
        return args[:i], args[i + 1:]
    return args, []


def main(argv):
    t = touches()
    cmd, args = argv[0], argv[1:]
    if cmd == "doit":
        return 0 if doit(args, t) else 1
    if cmd == "contient":
        return 0 if contient(args[0], t) else 1
    if cmd == "cibles":
        print(" ".join(cibles(*_motifs(args), t)))
        return 0
    if cmd == "roles":
        print(" ".join(roles(*_motifs(args), t)))
        return 0
    if cmd == "fiches":
        with open(args[0], "w", encoding="utf-8") as h:
            json.dump(fiches(t, os.environ.get("BASE", "")), h, ensure_ascii=False)
        return 0
    if cmd == "promtool":
        v, n, slo, tests = plan_promtool(t)
        print("P_VERITE=%d\nP_NIVEAUX=%d\nP_SLOTH='%s'\nP_TESTS='%s'" % (v, n, " ".join(slo), " ".join(tests)))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
