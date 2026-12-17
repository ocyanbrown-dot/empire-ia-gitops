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
import json
import os
import re
import subprocess
import sys

ETAT = os.path.expanduser("~/empire-ia/etat")
# Anti-glissement (Ocyan 17/12 17:15 « ce que je veux c'est que ça glisse pas ») : chaque commit appliqué devient aussi
# une mesure Prometheus, lue par node_exporter (collecteur textfile officiel) puis par le Prometheus de la tour.
# Le fichier est créé par le rôle node_exporter (root) et appartient à l'utilisateur ; on l'écrit sur place.
TEXTFILE = "/var/lib/prometheus/node-exporter/empire_gitops.prom"
OBJECTIF_S = 300  # objectif d'Ocyan : un commit vert appliqué en moins de 5 min
# Métriques DORA (délai de changement, fréquence de déploiement), coordination 17/12 22:02Z : histogramme Prometheus
# officiel du délai « valide » -> appliqué ; p50/p95 = histogram_quantile, déploiements par heure = increase(..[1h]).
SEUILS_S = (60, 120, 180, 300, 600, 1200, 1800, 3600)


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


def duree_valide_applique(cree, note, applique):
    """-> secondes entre « valide a avancé » et l'application ; sans note, depuis la création du commit (plus sévère)."""
    m = dict(re.findall(r"(\S+?)=(\S+)", note or ""))
    depart = iso(m["valide"]) if "valide" in m else cree
    return max(0, int((applique - depart).total_seconds()))


def metriques(etat_compteurs, secondes, applique_ts, code):
    """Met à jour les compteurs (dict) et renvoie le texte au format d'exposition Prometheus."""
    c = etat_compteurs
    c["appliques"] = int(c.get("appliques", 0)) + 1
    c["sous_objectif"] = int(c.get("sous_objectif", 0)) + (1 if secondes <= OBJECTIF_S else 0)
    seaux = c.setdefault("seaux", {})
    for s in SEUILS_S:
        seaux[str(s)] = int(seaux.get(str(s), 0)) + (1 if secondes <= s else 0)
    c["somme_s"] = int(c.get("somme_s", 0)) + int(secondes)
    lignes = [
        "# HELP empire_gitops_commits_appliques_total Commits verts appliqués sur la machine.",
        "# TYPE empire_gitops_commits_appliques_total counter",
        "empire_gitops_commits_appliques_total %d" % c["appliques"],
        "# HELP empire_gitops_commits_appliques_sous_5min_total Commits appliqués moins de 5 min après « valide ».",
        "# TYPE empire_gitops_commits_appliques_sous_5min_total counter",
        "empire_gitops_commits_appliques_sous_5min_total %d" % c["sous_objectif"],
        "# HELP empire_gitops_dernier_valide_a_applique_secondes Secondes entre « valide » et l'application, dernier commit.",
        "# TYPE empire_gitops_dernier_valide_a_applique_secondes gauge",
        "empire_gitops_dernier_valide_a_applique_secondes %d" % secondes,
        "# HELP empire_gitops_dernier_applique_timestamp_secondes Heure (epoch) du dernier commit appliqué.",
        "# TYPE empire_gitops_dernier_applique_timestamp_secondes gauge",
        "empire_gitops_dernier_applique_timestamp_secondes %d" % applique_ts,
        "# HELP empire_gitops_dernier_code_sortie Code de sortie du passage qui a appliqué le dernier commit.",
        "# TYPE empire_gitops_dernier_code_sortie gauge",
        "empire_gitops_dernier_code_sortie %s" % (code if str(code).isdigit() else "-1"),
        "# HELP empire_gitops_valide_a_applique_secondes Délai de changement DORA : de « valide » à appliqué.",
        "# TYPE empire_gitops_valide_a_applique_secondes histogram",
    ]
    lignes += ['empire_gitops_valide_a_applique_secondes_bucket{le="%d"} %d' % (s, c["seaux"][str(s)]) for s in SEUILS_S]
    lignes += ['empire_gitops_valide_a_applique_secondes_bucket{le="+Inf"} %d' % c["appliques"],
               "empire_gitops_valide_a_applique_secondes_sum %d" % c["somme_s"],
               "empire_gitops_valide_a_applique_secondes_count %d" % c["appliques"]]
    return "\n".join(lignes) + "\n"


def ecrire_metriques(secondes, applique, code):
    chemin_c = os.path.join(ETAT, "delais_compteurs.json")
    try:
        c = json.load(open(chemin_c, encoding="utf-8"))
    except (OSError, ValueError):
        c = {}
    texte = metriques(c, secondes, int(applique.timestamp()), code)
    with open(chemin_c, "w", encoding="utf-8") as f:
        json.dump(c, f)
    with open(os.path.join(ETAT, "empire_gitops.prom"), "w", encoding="utf-8") as f:
        f.write(texte)
    if os.access(TEXTFILE, os.W_OK):  # sur place : le dossier appartient à root, le fichier à l'utilisateur
        with open(TEXTFILE, "w", encoding="utf-8") as f:
            f.write(texte)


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
    ecrire_metriques(duree_valide_applique(cree, note, maintenant), maintenant, code)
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
    note = "barrieres_debut=2026-12-17T14:42:59Z valide=2026-12-17T14:48:18Z"
    if duree_valide_applique(cree, note, app) != 102 or duree_valide_applique(cree, "", app) != 430:
        ko.append("durée valide à appliqué")
    c = {}
    t1 = metriques(c, 102, 1, 0)
    metriques(c, 430, 2, 1)
    t2 = metriques(c, 61, 3, 0)
    if c["appliques"] != 3 or c["sous_objectif"] != 2 or "empire_gitops_commits_appliques_total 1\n" not in t1:
        ko.append("compteurs %s" % c)
    for x in ('_bucket{le="60"} 0', '_bucket{le="120"} 2', '_bucket{le="300"} 2', '_bucket{le="600"} 3',
              '_bucket{le="+Inf"} 3', "_sum 593", "_count 3"):
        if "empire_gitops_valide_a_applique_secondes" + x + "\n" not in t2:
            ko.append("histogramme " + x)
    print("DELAIS_OK" if not ko else "DELAIS_KO " + " ; ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    sys.exit(principal(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "?", sys.argv[3] if len(sys.argv) > 3 else None))
