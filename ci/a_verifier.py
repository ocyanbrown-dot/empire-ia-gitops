#!/usr/bin/env python3
"""Ce que la barrière 1 vérifie : seulement les fichiers changés et ce qui en dépend directement.

Ocyan 20/12 18:39Z : « Je veux plus de module qui revérifie l'intégralité à chaque fois. À partir de maintenant, le
module se revérifie lui-même une seule fois et c'est terminé. » (docs/RAPPELS.md [R-28]).

Ocyan 21/12 : « je veux plus de relecture complète de rien » ; « la relecture complète à la fin d'un chapitre, c'est
normal. Mais c'est la seule longue et complète qui devrait y avoir » (issue #697).

Entrées (variables d'environnement, posées par .github/workflows/barrieres.yml) :
  TOUCHES  fichier qui liste les chemins changés, un par ligne ; absent = tout, sur un poste seulement (refusé en CI)
  COMPLET  « true » = grosse vérification (étiquette « chapitre » ou lancement manuel « complet »), seul chemin de la CI
           qui relit tout
  BASE     commit de base de la PR ou du push, pour comparer les fiches et les variables (HEAD^1 si absent)
Changer un vérificateur (ce fichier, ci/verifs.sh, barrieres.yml, une politique, un outil) ne relit pas le dépôt : le
vérificateur se teste lui-même sur ses petits échantillons fixes (ci/verifs.sh echantillons, témoins ci-dessous).

  a_verifier.py doit MOTIF...                code 0 si une vérification de ces fichiers doit jouer, 3 sinon
  a_verifier.py cibles CIBLE...              les fichiers changés parmi CIBLE
  a_verifier.py roles                        rôles dont les liens sont à vérifier, « * » pour tous
  a_verifier.py contient REGEX               code 0 si un fichier changé contient ce texte, 3 sinon
  a_verifier.py fiches SORTIE                fiches nouvelles ou changées de docs/SLO_MODULES.json
  a_verifier.py fiches_niveaux SORTIE        les mêmes, et celles que le test des niveaux cite s'il doit jouer
  a_verifier.py documents ENTREE             garde dans le JSON de regles.py les seuls documents changés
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

BARRIERE = ("ci/verifs.sh", "ci/a_verifier.py", ".github/workflows/barrieres.yml")
# Témoins : quand la barrière ou un outil change, elle se prouve sur eux, jamais sur tout le dépôt.
TEMOIN_SLO = "slo/eau.yaml"
TEMOINS_LIENS = {"falco", "onwatch"}  # un dépôt apt, et le lien de téléchargement du 404 du lot 9b2
TESTS_PROM = "outils/tests_prometheus/*.yml"
VERITE = "roles/verite/templates/regles_verite.yml.j2"
FICHES = "docs/SLO_MODULES.json"
NIVEAUX = ("roles/verite/templates/regles_niveaux.yml.j2", FICHES)
TEST_NIVEAUX = "outils/tests_prometheus/niveaux.yml"
SLOTH_VERSION = "roles/verite/defaults/main.yml"


def touches():
    f = os.environ.get("TOUCHES")
    if not f:
        if os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("COMPLET") != "true":
            sys.exit("::error title=R-28::TOUCHES absent : la liste des fichiers changés manque, refus de tout relire")
        return None
    with open(f, encoding="utf-8") as h:
        return [l.strip() for l in h if l.strip()]


def tout(t):
    return t is None or os.environ.get("COMPLET") == "true"


def base_git():
    return os.environ.get("BASE") or "HEAD^1"


def a_la_base(chemin):
    """Texte d'un fichier au commit de base. Base illisible = rouge avec sa cause, jamais un repli sur tout le dépôt."""
    r = subprocess.run(["git", "show", "%s:%s" % (base_git(), chemin)], capture_output=True, text=True)
    if r.returncode != 0:
        if subprocess.run(["git", "cat-file", "-e", base_git() + "^{commit}"], capture_output=True).returncode == 0:
            return ""  # fichier nouveau
        sys.exit("::error title=R-28::commit de base %s illisible : %s" % (base_git(), r.stderr.strip()))
    return r.stdout


def correspond(f, motifs):
    return any(fnmatch.fnmatchcase(f, m) for m in motifs)


def doit(motifs, t):
    return tout(t) or any(correspond(f, motifs) for f in t)


def cibles(motifs, t):
    if tout(t):
        return sorted({f for m in motifs for f in glob.glob(m) if os.path.isfile(f)})
    return sorted({f for f in t if correspond(f, motifs) and os.path.isfile(f)})


def _variables_changees(t):
    """Noms des variables de group_vars et host_vars dont la valeur diffère entre la base et la tête."""
    noms = set()
    for f in t:
        if correspond(f, ["group_vars/*.yml", "host_vars/*.yml"]):
            avant = yaml.safe_load(a_la_base(f)) or {}
            apres = {}
            if os.path.isfile(f):
                with open(f, encoding="utf-8") as h:
                    apres = yaml.safe_load(h) or {}
            noms |= {k for k in set(avant) | set(apres) if avant.get(k) != apres.get(k)}
    return noms


def roles(t):
    if tout(t):
        return ["*"]
    r = {f.split("/")[1] for f in t if correspond(f, ["roles/*/tasks/*", "roles/*/defaults/*"])}
    noms = _variables_changees(t)
    if noms:
        # Une variable partagée change : seulement les rôles qui la citent.
        cite = re.compile(r"\b(%s)\b" % "|".join(map(re.escape, sorted(noms))))
        for f in glob.glob("roles/*/tasks/*.yml") + glob.glob("roles/*/defaults/*.yml"):
            with open(f, encoding="utf-8") as h:
                if cite.search(h.read()):
                    r.add(f.split("/")[1])
    if any(f in BARRIERE or f == "outils/liens_roles.py" for f in t):
        r |= TEMOINS_LIENS
    return sorted(r)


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


def fiches(t):
    with open(FICHES, encoding="utf-8") as h:
        neuf = json.load(h)
    if tout(t):
        return neuf
    avant = a_la_base(FICHES)
    vieux = {json.dumps(m, sort_keys=True) for m in json.loads(avant)["modules"]} if avant else set()
    return dict(neuf, modules=[m for m in neuf["modules"] if json.dumps(m, sort_keys=True) not in vieux])


def _fiches_citees():
    """Numéros des fiches dont le test des niveaux se sert pour prouver le calcul."""
    with open(TEST_NIVEAUX, encoding="utf-8") as h:
        return {n for g in re.findall(r"""numero['"]?\s*(?:=~?|:)\s*"([\d|]+)\"""", h.read()) for n in g.split("|")}


def _test_niveaux(t):
    """Le test du calcul joue si le calcul (gabarit), le test, ou une fiche dont il se sert a changé."""
    return any(f in (NIVEAUX[0], TEST_NIVEAUX) for f in t) or (
        FICHES in t and bool({str(m["numero"]) for m in fiches(t)["modules"]} & _fiches_citees()))


def fiches_niveaux(t):
    """Fiches rendues pour promtool. 20 et 21/12 : une fiche changée rendait les 589 et rejouait tout le test des
    niveaux dessus (7 à 12 min à chaque module, issue #697)."""
    d = fiches(t)
    if tout(t) or not _test_niveaux(t):
        return d
    vues = {str(m["numero"]) for m in d["modules"]} | _fiches_citees()
    with open(FICHES, encoding="utf-8") as h:
        return dict(d, modules=[m for m in json.load(h)["modules"] if str(m["numero"]) in vues])


def documents(entree, t):
    with open(entree, encoding="utf-8") as h:
        d = json.load(h)
    if not tout(t):
        d["documents"] = [x for x in d["documents"] if x["fichier"] in t]
    return d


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
    """Vrai si sloth_version diffère entre la base et la tête ; vrai aussi en cas de doute."""
    try:
        avant = subprocess.run(["git", "show", "%s:%s" % (base_git(), SLOTH_VERSION)], capture_output=True, text=True,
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
        if f in BARRIERE or (f == SLOTH_VERSION and _sloth_change()):
            # La barrière ou la version de Sloth change : preuve sur un seul objectif témoin et son test, pas sur les 51.
            rendus.add(_sortie_de(TEMOIN_SLO))
        elif os.path.isfile(f) and _sortie_de(f):
            rendus.add(_sortie_de(f))
    choisis, a_rendre = [], set(rendus)
    for test in tests:
        with open(test, encoding="utf-8") as h:
            besoins = set((yaml.safe_load(h) or {}).get("rule_files") or [])
        # Seulement les règles changées, pas celles rendues pour un test ; le test des niveaux a sa propre condition.
        if _test_niveaux(t) if test == TEST_NIVEAUX else (test in t or besoins & rendus):
            choisis.append(test)
            a_rendre |= besoins
    slo = [s for s in tous_slo if _sortie_de(s) in a_rendre]
    return "/tmp/regles_verite.yml" in a_rendre, "/tmp/regles_niveaux.yml" in a_rendre, slo, choisis


def main(argv):
    t = touches()
    cmd, args = argv[0], argv[1:]
    if cmd == "doit":
        return 0 if doit(args, t) else 3
    if cmd == "contient":
        return 0 if contient(args[0], t) else 3
    if cmd == "cibles":
        print(" ".join(cibles(args, t)))
        return 0
    if cmd == "roles":
        print(" ".join(roles(t)))
        return 0
    if cmd in ("fiches", "fiches_niveaux", "documents"):
        d = {"fiches": fiches, "fiches_niveaux": fiches_niveaux}[cmd](t) if cmd != "documents" else documents(args[0], t)
        with open(args[0], "w", encoding="utf-8") as h:
            json.dump(d, h, ensure_ascii=False)
        return 0
    if cmd == "promtool":
        v, n, slo, tests = plan_promtool(t)
        print("P_VERITE=%d\nP_NIVEAUX=%d\nP_SLOTH='%s'\nP_TESTS='%s'" % (v, n, " ".join(slo), " ".join(tests)))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
