#!/usr/bin/env python3
"""Où part le temps entre un commit et son application (Ocyan 15:11 « pk chaque étape prend autant de temps »).

Appelé après chaque passage ansible-pull (ExecStopPost). Lit dans le clone que ansible-pull a fait :
  - l'heure du commit (git log),
  - la note « ci » posée par la 3e barrière GitHub (git notes : début des barrières, durée du lint et de Molecule,
    heure où « valide » a avancé),
et ajoute une ligne à ~/empire-ia/etat/delais.txt seulement quand un nouveau commit a été appliqué.
Aussi : etat/rythme.txt (une ligne courte, ancienne preuve gardée) et le compte des modules relancé.

  delais.py <clone> <code de sortie> [compte_modules.py]
  delais.py --tester
"""
import datetime
import os
import re
import subprocess
import sys

ETAT = os.path.expanduser("~/empire-ia/etat")


def iso(t):
    return datetime.datetime.fromisoformat(t.replace("Z", "+00:00"))


def ligne(commit, cree, note, applique, code):
    """-> texte d'une ligne de delais.txt. note = texte de la note ci (peut être vide)."""
    h = lambda d: d.astimezone().strftime("%H:%M:%S")  # noqa: E731
    morceaux = ["commit %s créé %s" % (commit, h(cree))]
    m = dict(re.findall(r"(\S+?)=(\S+)", note or ""))
    if "barrieres_debut" in m and "valide" in m:
        deb, val = iso(m["barrieres_debut"]), iso(m["valide"])
        morceaux.append("attente avant barrières %d s" % (deb - cree).total_seconds())
        morceaux.append("barrières %d s (%s)" % ((val - deb).total_seconds(),
                        ", ".join("%s %s" % (k, v) for k, v in m.items() if k not in ("barrieres_debut", "valide"))))
        morceaux.append("valide %s" % h(val))
        morceaux.append("de valide à appliqué %d s" % (applique - val).total_seconds())
    else:
        morceaux.append("barrières : note absente")
    morceaux.append("appliqué %s, total %d s, code de sortie %s" % (h(applique), (applique - cree).total_seconds(), code))
    return " | ".join(morceaux)


def principal(clone, code, compte=None):
    g = lambda *a: subprocess.run(["git", "-C", clone] + list(a), capture_output=True, text=True, timeout=60)  # noqa: E731
    if str(code) == "75":  # verrou pris par le passage complet : rien appliqué, le clone peut être en pleine mise à jour
        return 0
    c = g("rev-parse", "--short", "HEAD").stdout.strip()
    dernier = os.path.join(ETAT, "rythme_dernier")
    if not c or (os.path.exists(dernier) and open(dernier).read().strip() == c):
        return 0
    g("fetch", "-q", "origin", "refs/notes/ci:refs/notes/ci")
    note = g("notes", "--ref=ci", "show", "HEAD").stdout.strip()
    cree = datetime.datetime.fromtimestamp(int(g("log", "-1", "--format=%ct").stdout.strip()), datetime.timezone.utc)
    maintenant = datetime.datetime.now(datetime.timezone.utc)
    t = ligne(c, cree, note, maintenant, code)
    os.makedirs(ETAT, exist_ok=True)
    with open(os.path.join(ETAT, "delais.txt"), "a", encoding="utf-8") as f:
        f.write("%s %s\n" % (maintenant.astimezone().strftime("%d/%m"), t))
    with open(os.path.join(ETAT, "rythme.txt"), "a", encoding="utf-8") as f:
        f.write("%s commit %s appliqué %d s après sa création (barrières GitHub comprises), code de sortie %s\n"
                % (maintenant.astimezone().strftime("%d/%m %H:%M:%S"), c, (maintenant - cree).total_seconds(), code))
    open(dernier, "w").write(c + "\n")
    if compte and os.path.exists(compte):
        subprocess.run([sys.executable, compte], capture_output=True, timeout=300)
    return 0


def tester():
    u = datetime.timezone.utc
    cree = datetime.datetime(2026, 12, 17, 14, 42, 50, tzinfo=u)
    app = datetime.datetime(2026, 12, 17, 14, 50, 0, tzinfo=u)
    t = ligne("9cdfd37", cree, "barrieres_debut=2026-12-17T14:42:59Z valide=2026-12-17T14:48:18Z ansible-lint=59s Molecule=246s",
              app, 0)
    ko = [x for x in ("attente avant barrières 9 s", "barrières 319 s", "ansible-lint 59s", "de valide à appliqué 102 s",
                      "total 430 s") if x not in t]
    if "note absente" not in ligne("x", cree, "", app, 0):
        ko.append("sans note")
    print("DELAIS_OK" if not ko else "DELAIS_KO " + " ; ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    sys.exit(principal(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "?", sys.argv[3] if len(sys.argv) > 3 else None))
