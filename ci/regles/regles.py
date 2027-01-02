#!/usr/bin/env python3
"""Chaque règle d'Ocyan a un test que la CI joue (Ocyan 17/12 18:18Z).

Pourquoi : une règle écrite en texte peut être oubliée par un agent ; une règle vérifiée par la CI ne peut être brisée
par aucun commit. Les règles vivent dans docs/FOCUS.md et docs/RAPPELS.md, chacune avec un identifiant ([F-NN], [R-NN]).
Le tableau de docs/REGLES_TESTS.md dit, pour chaque identifiant, quel test la vérifie et ce qu'il vérifie.

  regles.py extraire --sortie F.json   règles + tableau, chaque test résolu dans le dépôt (lu par policy/regles)
  regles.py verifier                   joue les tests statiques sur le dépôt ; avertit pour chaque règle sans test
  regles.py fixtures --sortie DOSSIER  échantillons volontairement fautifs : chaque test Python doit les refuser
                                       (sinon sortie 1) ; écrit aussi les échantillons que Conftest doit refuser

Références de test dans le tableau :
  nom                     test statique de ce fichier (TESTS ci-dessous)
  conftest:policy/X       politique Conftest jouée par ci/verifs.sh (--policy policy/X)
  sonde:N                 sonde Gatus N déclarée dans un modèle de rôle (vérification à l'exécution)
  essai:chemin            script dont l'essai « chemin --tester » est joué par ci/verifs.sh
  motif:chemin:texte      le fichier contient ce texte (le vérificateur d'exécution existe et fait ce travail)
  sans test               aucune vérification possible ou existante : dit en avertissement, jamais inventé
"""
import argparse
import glob
import json
import os
import re
import shutil
import sys
import tempfile

import yaml

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOCS_REGLES = [("docs/FOCUS.md", "F"), ("docs/RAPPELS.md", "R")]
TABLEAU = "docs/REGLES_TESTS.md"
FRAGMENTS = "changements.d"  # un fichier par branche (changements.d/README.md) ; CHANGEMENTS.md est figé
EXTS_SCRIPT = (".py", ".sh", ".mjs", ".js", ".ps1", ".bash")
RE_ID = re.compile(r"\[([FR]-\d{2})\]")
RE_DEBUT = re.compile(r"^(?:\d+\.\s+|-\s+)?((?:\[[FR]-\d{2}\]\s*)*)")


def lire(racine, chemin):
    with open(os.path.join(racine, chemin), encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------- extraction des règles et du tableau

def regles(racine):
    """Chaque début de règle : élément de liste à la colonne 0, ou début de paragraphe (après une ligne vide).
    Ne sont pas des règles : les titres (#), les suites de paragraphe, les lignes d'annonce qui finissent par « : »."""
    out = []
    for chemin, prefixe in DOCS_REGLES:
        avant = ""
        for n, l in enumerate(lire(racine, chemin).splitlines(), 1):
            debut = (l[:1] not in ("", " ", "\t", "#") and not l.rstrip().endswith(":")
                     and (avant.strip() == "" or re.match(r"^(\d+\.|-)\s", l)))
            if debut:
                ids = RE_ID.findall(RE_DEBUT.match(l).group(1))
                out.append({"fichier": chemin, "ligne": n, "texte": l.strip()[:100], "ids": ids,
                            "prefixe_ok": all(i.startswith(prefixe + "-") for i in ids), "index": len(out)})
            avant = l
    return out


def tableau(racine):
    lignes, dedans = [], False
    for l in lire(racine, TABLEAU).splitlines():
        if l.startswith("## "):
            dedans = l.strip() == "## Tableau"
            continue
        if not dedans or not l.startswith("|") or re.match(r"^\|[-| :]+\|$", l.strip()):
            continue
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if len(c) < 4 or c[0] == "règle":
            continue
        lignes.append({"id": c[0], "test": c[1].strip("`"), "categorie": c[2], "quoi": c[3]})
    return lignes


def sondes_declarees(racine):
    noms = set()
    for f in glob.glob(os.path.join(racine, "roles/*/templates/*.j2")) + glob.glob(os.path.join(racine, "roles/*/files/*.y*ml")):
        with open(f, encoding="utf-8", errors="replace") as h:
            noms.update(re.findall(r"name:\s*[\"']?([A-Za-z0-9_.{}\- ]+?)[\"']?\s*[,}\n]", h.read()))
    return {n.strip() for n in noms}


def resoudre(racine, l, verifs):
    """(résolu, détail, catégorie attendue) : le test nommé existe vraiment dans le dépôt et la CI le joue."""
    t = l["test"]
    if t == "sans test":
        return True, "", "sans test"
    if t.startswith("conftest:"):
        p = t.split(":", 1)[1]
        ok = bool(glob.glob(os.path.join(racine, p, "*.rego"))) and ("--policy %s " % p) in verifs
        return ok, "" if ok else "politique absente ou pas jouée par ci/verifs.sh", "statique"
    if t.startswith("sonde:"):
        n = t.split(":", 1)[1]
        ok = n in sondes_declarees(racine)
        return ok, "" if ok else "aucune sonde Gatus de ce nom dans roles/*/templates", "exécution"
    if t.startswith("essai:"):
        p = t.split(":", 1)[1]
        # [R-28] : « essai CHEMIN » dans ci/verifs.sh joue « CHEMIN --tester » quand ce script change.
        joue = ("%s --tester" % p) in verifs or re.search(r"^\s*essai %s$" % re.escape(p), verifs, re.M)
        ok = os.path.isfile(os.path.join(racine, p)) and bool(joue)
        return ok, "" if ok else "script absent ou essai --tester pas joué par ci/verifs.sh", "exécution"
    if t.startswith("motif:"):
        _, p, texte = t.split(":", 2)
        f = os.path.join(racine, p)
        ok = os.path.isfile(f) and texte in lire(racine, p)
        return ok, "" if ok else "fichier absent ou sans « %s »" % texte, "exécution"
    ok = t in TESTS
    return ok, "" if ok else "aucun test statique de ce nom dans ci/regles/regles.py", "statique"


def extraire(racine):
    verifs = lire(racine, "ci/verifs.sh")
    table = []
    for l in tableau(racine):
        ok, detail, attendue = resoudre(racine, l, verifs)
        if ok and l["categorie"] != attendue:
            ok, detail = False, "classé « %s », attendu « %s »" % (l["categorie"], attendue)
        table.append(dict(l, resolu=ok, detail=detail))
    rs = regles(racine)
    for r in rs:
        if not r["prefixe_ok"]:
            table.append({"id": r["ids"][0], "test": "-", "categorie": "-", "quoi": "", "resolu": False,
                          "detail": "%s ligne %d : préfixe d'identifiant faux pour ce fichier" % (r["fichier"], r["ligne"])})
    return {"regles": rs, "table": table, "documents": documents(racine)}


DOCS_A_JOUR = ("docs/*.md", "CLAUDE.md", "AGENTS.md")


def documents(racine):
    """[F-32] (Ocyan 19/12 19:10Z) : le texte des documents écrits, lu par policy/docs (Conftest), qui refuse tout ancien
    plafond du VPS écrit hors des mots d'Ocyan entre « »."""
    out = []
    for motif in DOCS_A_JOUR:
        for f in sorted(glob.glob(os.path.join(racine, motif))):
            out.append({"fichier": os.path.relpath(f, racine), "texte": lire(racine, os.path.relpath(f, racine))})
    return out


# ---------------------------------------------------------------- tests statiques (un par règle ou groupe de règles)

def t_focus_par_lot(racine):
    """[F-00] et [F-08] : chaque lot dit en une ligne lequel des six points il sert. Depuis le 17/12 19:21Z, chaque
    entrée est un fragment changements.d/<branche>.md (CHANGEMENTS.md est figé) : chaque entrée « ## » d'un fragment
    cite « FOCUS point N ». Les entrées d'intégration (fusion de travail déjà décrit) ne sont pas des lots."""
    fautes = []
    dossier = os.path.join(racine, FRAGMENTS)
    if not os.path.isdir(dossier):
        return ["%s/ a disparu : plus aucun endroit où chaque lot dit son point du FOCUS" % FRAGMENTS]
    for nom in sorted(os.listdir(dossier)):
        if not nom.endswith(".md") or nom == "README.md":
            continue
        texte = lire(racine, os.path.join(FRAGMENTS, nom))
        for e in re.split(r"(?m)^(?=## )", texte):
            if not e.startswith("## "):
                continue
            titre = e.splitlines()[0]
            if "intégration" in titre.lower():
                continue
            if not re.search(r"(?i)focus\W{0,3}points?\s*[1-6]", e):
                fautes.append("%s/%s « %s » : ne dit pas quel point du FOCUS le lot sert (« FOCUS point N »)"
                              % (FRAGMENTS, nom, titre[3:70]))
    return fautes

def t_hermes_charge_focus_rappels(racine):
    """[F-09] et [R-00] : FOCUS.md puis RAPPELS.md sont écrits dans SOUL.md de Hermes à chaque passage, et la sonde
    charte-chargee compare SOUL.md à ces fichiers."""
    fautes = []
    d = yaml.safe_load(lire(racine, "roles/hermes_config/defaults/main.yml"))
    if d.get("hermes_focus_source") != "docs/FOCUS.md":
        fautes.append("hermes_focus_source n'est plus docs/FOCUS.md")
    if d.get("hermes_rappels_source") != "docs/RAPPELS.md":
        fautes.append("hermes_rappels_source n'est plus docs/RAPPELS.md")
    if "hermes_focus_source" not in str(d.get("hermes_focus_seul", "")):
        fautes.append("hermes_focus_seul ne lit plus hermes_focus_source")
    if "hermes_rappels_source" not in str(d.get("hermes_rappels_texte", "")):
        fautes.append("hermes_rappels_texte ne lit plus hermes_rappels_source")
    ft = str(d.get("hermes_focus_texte", ""))
    if not ("hermes_focus_seul" in ft and "hermes_rappels_texte" in ft and ft.index("hermes_focus_seul") < ft.index("hermes_rappels_texte")):
        fautes.append("hermes_focus_texte ne met plus les rappels juste après le focus")
    if not str(d.get("hermes_charte_texte", "")).lstrip("{ ").startswith("hermes_focus_texte"):
        fautes.append("hermes_charte_texte ne commence plus par le focus et les rappels")
    if "hermes_charte_texte" not in str(d.get("hermes_regles_texte", "")):
        fautes.append("hermes_regles_texte ne contient plus la charte (donc ni le focus ni les rappels)")
    taches = yaml.safe_load(lire(racine, "roles/hermes_config/tasks/main.yml")) or []
    soul = [t for t in taches if isinstance(t, dict) and "SOUL.md" in str(t.get("ansible.builtin.blockinfile", {}).get("path", ""))]
    if not any("hermes_regles_texte" in str(t["ansible.builtin.blockinfile"].get("block", "")) for t in soul):
        fautes.append("aucune tâche blockinfile n'écrit hermes_regles_texte dans SOUL.md")
    sonde = [t for t in taches if isinstance(t, dict) and "charte-chargee" in str(t.get("loop", ""))]
    if not any("hermes_charte_texte" in str(t.get("loop", "")) for t in sonde):
        fautes.append("la sonde charte-chargee ne compare plus SOUL.md à hermes_charte_texte")
    return fautes


def scripts_du_depot(racine):
    out = []
    for d in ("files", "templates"):
        for f in glob.glob(os.path.join(racine, "roles", "*", d, "**", "*"), recursive=True):
            nom = f[:-3] if f.endswith(".j2") else f
            if os.path.isfile(f) and nom.endswith(EXTS_SCRIPT):
                out.append(os.path.relpath(f, racine))
    return sorted(out)


def t_pieces_depot_listees(racine):
    """[F-05] zéro maison : aucun nouveau script maison livré par les rôles sans être inscrit dans
    ci/regles/pieces_depot.txt (relevé du 17/12)."""
    connus = {l.strip() for l in lire(racine, "ci/regles/pieces_depot.txt").splitlines() if l.strip() and not l.startswith("#")}
    return ["%s : nouvelle pièce maison livrée par le dépôt, absente de ci/regles/pieces_depot.txt (zéro maison)" % p
            for p in scripts_du_depot(racine) if p not in connus]


def variables_machines(racine):
    """Toutes les variables d'hôte : inventory/hosts.yml (hosts de chaque groupe) et host_vars/*.yml."""
    out = []

    def parcourir(g):
        if not isinstance(g, dict):
            return
        for h in (g.get("hosts") or {}).values():
            if isinstance(h, dict):
                out.append(h)
        for e in (g.get("children") or {}).values():
            parcourir(e)
    inv = yaml.safe_load(lire(racine, "inventory/hosts.yml")) or {}
    for g in inv.values():
        parcourir(g)
    for f in glob.glob(os.path.join(racine, "host_vars", "*.yml")):
        with open(f, encoding="utf-8") as h:
            v = yaml.safe_load(h)
        if isinstance(v, dict):
            out.append(v)
    return out


def t_retraits_suivis(racine):
    """[F-05] jamais retiré sans suite et [R-01] : chaque unité maison dont le dépôt supprime le fichier
    (modules_retires_fichiers_*) est inscrite dans « Retraits faits par le dépôt » de docs/PIECES_MAISON.md, que
    suivi_pieces.py lit à chaque passage (REMPLACÉE, RÉPOND ou TROU) ; chaque remplaçant déclaré a un nom."""
    fautes = []
    doc, dedans, retraits = lire(racine, "docs/PIECES_MAISON.md"), False, ""
    for l in doc.splitlines():
        if l.startswith("## "):
            dedans = l.strip() == "## Retraits faits par le dépôt"
            continue
        if dedans:
            retraits += l + "\n"
    for v in variables_machines(racine):
        for cle, val in v.items():
            if cle.startswith("modules_retires_fichiers_"):
                for u in val or []:
                    if not re.search(r"(?<![\w.-])%s(?![\w-])" % re.escape(u), retraits):
                        fautes.append("%s : fichier retiré sans ligne dans « Retraits faits par le dépôt » (docs/PIECES_MAISON.md)" % u)
            if cle.startswith("modules_retires_remplacants_"):
                for u, r in (val or {}).items():
                    if not str(r or "").strip():
                        fautes.append("%s : remplaçant vide (jamais retiré sans suite)" % u)
    if "suivi_pieces.py" not in lire(racine, "roles/ansible_pull/defaults/main.yml"):
        fautes.append("gitops_compte ne lance plus suivi_pieces.py après chaque passage (le suivi des retraits ne tourne plus)")
    return fautes


def t_charte_vue_par_tous(racine):
    """[F-04] : la charte, le focus et les rappels sont dans les fichiers de règles de chaque agent : AGENTS.md et
    CLAUDE.md du dépôt les nomment, et hermes_config écrit la charte dans les fichiers de règles des autres agents."""
    fautes = []
    for f, attendus in (("AGENTS.md", ("docs/FOCUS.md", "docs/RAPPELS.md", "docs/CHARTE_STATUTS.md")),
                        ("CLAUDE.md", ("@docs/FOCUS.md", "@docs/RAPPELS.md", "@docs/CHARTE_STATUTS.md"))):
        t = lire(racine, f)
        fautes += ["%s ne charge plus %s" % (f, a) for a in attendus if a not in t]
    taches = yaml.safe_load(lire(racine, "roles/hermes_config/tasks/main.yml")) or []
    if not any(isinstance(t, dict) and "hermes_agents_regles" in str(t.get("loop", ""))
               and "hermes_charte_texte" in str(t.get("ansible.builtin.blockinfile", {}).get("block", "")) for t in taches):
        fautes.append("hermes_config n'écrit plus la charte dans les fichiers de règles des agents (hermes_agents_regles)")
    return fautes


# Charte, niveau 5 condition b (règle du 19/12 03:19Z, après la preuve slo-prometheus restée verte alors que le portable
# n'avait aucune mesure de CPU) : une preuve vérifie le travail, pas seulement la réponse.
PHRASE_PREUVE_TRAVAIL = "Une preuve vérifie le travail, pas seulement la réponse"
PREUVES_REPONSE_SEULE = "ci/regles/preuves_reponse_seule.txt"
PREUVES_REPONSE_SEULE_MAX = 3  # liste figée le 19/12 : elle ne peut que descendre
# Définition testable d'une preuve « réponse seule » : la sli_requete de la fiche (docs/SLO_MODULES.json) nomme au moins
# un signal de vie (RE_SIGNAL_VIE : métrique up, connexion ouverte *_connected, adresse de santé /health, /-/ready,
# /-/healthy, /readyz, /livez, « is-active », « HTTP 200 », [STATUS] == 200, « vivant », « vie », « répond ») et aucun
# signal de travail (RE_SIGNAL_TRAVAIL : canari, témoin, compte, nombre, part des, compteur _total, increase(, « seulement
# si », relevé, écart, ratio, journal, essai, lecture d'une API, seuil « plus de » ou « moins de », contenu rendu ou
# contenu attendu, PONG, bout en bout, appel réel).
RE_SIGNAL_VIE = re.compile(r"\bup\b|_connected\b|/health\w*|/-/ready|/-/healthy|/readyz|/livez|\bis-active\b|\bHTTP 200\b"
                           r"|\[STATUS\] == 200|\bvivant\b|\bvie\b|répond(?! active)")
RE_SIGNAL_TRAVAIL = re.compile(r"(?i)canari|témoin|compte|nombre|part des|_total|increase\(|seulement si|relevé|écart|ratio"
                               r"|journal|essai|lit l'API|plus de \d|moins de \d|rend |contient|PONG|bout en bout"
                               r"|appel réel|vrai appel")


def preuves_reponse_seule(racine):
    """Fiches dont la preuve ne vérifie que la réponse du module : « <numéro> <cle_sonde> »."""
    try:
        modules = json.loads(lire(racine, "docs/SLO_MODULES.json")).get("modules", [])
    except ValueError:
        return set()
    return {"%s %s" % (m.get("numero"), m.get("cle_sonde") or "-") for m in modules
            if RE_SIGNAL_VIE.search(m.get("sli_requete", "")) and not RE_SIGNAL_TRAVAIL.search(m.get("sli_requete", ""))}


def t_preuve_travail(racine):
    """Charte, niveau 5 condition b : une preuve qui vérifie seulement que le module répond (statut 200, up, ready,
    health) prouve RÉPOND, jamais EN SERVICE. La charte porte la phrase ; les fiches dont la preuve ne vérifie que la
    réponse sont dans la liste figée, qui ne peut que descendre ; Prometheus a un 2e objectif qui vérifie son travail
    (part des machines du système mesurées) ; la sonde Gatus slo-<service> juge le pire objectif du service."""
    fautes = []
    charte = re.sub(r"\s+", " ", lire(racine, "docs/CHARTE_STATUTS.md"))
    i, j = charte.find("b. "), charte.find("c. ")
    if PHRASE_PREUVE_TRAVAIL not in charte[i:j] or "prouve RÉPOND, jamais EN SERVICE" not in charte[i:j]:
        fautes.append("docs/CHARTE_STATUTS.md niveau 5 condition b : « %s » absente" % PHRASE_PREUVE_TRAVAIL)
    if not os.path.isfile(os.path.join(racine, PREUVES_REPONSE_SEULE)):
        return fautes + ["%s absent" % PREUVES_REPONSE_SEULE]
    figees = set(lignes_liste(racine, PREUVES_REPONSE_SEULE))
    if len(figees) > PREUVES_REPONSE_SEULE_MAX:
        fautes.append("%s : %d preuves qui ne vérifient que la réponse, plus que les %d figées le 19/12"
                      % (PREUVES_REPONSE_SEULE, len(figees), PREUVES_REPONSE_SEULE_MAX))
    vues = preuves_reponse_seule(racine)
    for f in sorted(vues - figees):
        fautes.append("docs/SLO_MODULES.json fiche %s : sa preuve ne vérifie que la réponse (statut 200, up, ready, "
                      "health) ; elle prouve RÉPOND, jamais EN SERVICE : mesurer le travail" % f)
    for f in sorted(figees - vues):
        fautes.append("%s : « %s » vérifie maintenant le travail, la retirer de la liste" % (PREUVES_REPONSE_SEULE, f))
    slo = yaml.safe_load(lire(racine, "slo/prometheus.yaml") or "{}") or {}
    if not any("machine:plafond_cpu:pourcent unless on(machine) machine:cpu_travail:pourcent" in str(o.get("sli"))
               for o in slo.get("slos", [])):
        fautes.append("slo/prometheus.yaml : objectif « mesure des machines » absent (part des machines de "
                      "machine:plafond_cpu:pourcent qui ont machine:cpu_travail:pourcent)")
    gatus = lire(racine, "roles/verite/templates/57-verite.yaml.j2")
    k = gatus.find("- name: slo-{{ s }}\n")
    if k < 0 or "query={{ ('min(1 - (slo:sli_error" not in gatus[k:k + 400]:
        fautes.append("roles/verite/templates/57-verite.yaml.j2 : la sonde slo-<service> ne juge pas le pire objectif (min)")
    return fautes


def t_eau_nomad_prefect(racine):
    """[R-10] l'eau = Nomad (répartition de charge) ; Prefect = orchestration. Depuis [R-18] (Ocyan 18/12 21:51Z,
    « parfait »), les workers Prefect tournent comme jobs Nomad, mais sans machine imposée : aucun job de nomad/jobs qui
    lance « prefect worker » n'a de contrainte ou d'affinité sur le nom, l'appareil ou la classe d'une machine, ni ne
    vise un groupe de machines à part."""
    fautes = []
    for f in sorted(glob.glob(os.path.join(racine, "nomad/jobs/*.hcl"))):
        rel = os.path.relpath(f, racine)
        texte = lire(racine, rel)
        if not re.search(r"prefect\W[^\n]*worker", texte):
            continue
        # Une contrainte ou une affinité qui vise une machine impose la machine ; lire son nom pour nommer le worker,
        # non.
        blocs = re.findall(r"(?s)\b(?:constraint|affinity)\s*\{.*?\}", texte)
        if any(re.search(r"node\.unique\.|meta\.appareil|attr\.unique\.hostname|node\.class", b) for b in blocs) \
                or re.search(r'(?m)^\s*node_pool\s*=\s*"(?!default|all)', texte):
            fautes.append("%s : worker Prefect avec une machine imposée ; Nomad le place ([R-18])" % rel)
    for doc in ("docs/FOCUS.md", "docs/RAPPELS.md"):
        if "l'eau = Nomad (répartition de charge) ; Prefect = orchestration" not in lire(racine, doc):
            fautes.append("%s ne dit pas « l'eau = Nomad (répartition de charge) ; Prefect = orchestration »" % doc)
    if "Les workers Prefect tournent comme jobs Nomad, sans machine imposée (Ocyan 18/12 21:51Z" \
            not in lire(racine, "docs/RAPPELS.md").replace("\n   ", " "):
        fautes.append("docs/RAPPELS.md [R-10] ne dit pas que les workers Prefect tournent comme jobs Nomad "
                      "(Ocyan 18/12 21:51Z)")
    return fautes


JOB_WORKERS = "nomad/jobs/prefect-worker.nomad.hcl"


def t_workers_prefect_nomad(racine):
    """[R-18] point 3 (Ocyan 18/12 21:51Z) : le job des workers Prefect existe dans nomad/jobs, de type system (un worker
    par machine du groupe « default », posé par Nomad), écoute la file commune du pool eau, n'est posé que là où le client
    annonce sa file (meta prefect_file is_set), et n'est soumis que par le play « Jobs Nomad » du VPS. Partiel : la preuve qu'un travail y atterrit est
    lue dans Nomad et dans eau.txt, pas ici."""
    fautes = []
    job = lire(racine, JOB_WORKERS)
    if not job:
        return ["%s absent : les workers Prefect ne sont pas des jobs Nomad" % JOB_WORKERS]
    if not re.search(r'(?m)^\s*type\s*=\s*"system"', job):
        fautes.append("%s : pas de type system (un worker par machine, posé par Nomad)" % JOB_WORKERS)
    n = job.count("\"worker\", \"start\"")
    if not n or job.count("\"--pool\", \"eau\"") != n or job.count("\"--work-queue\", \"commun\"") != n:
        fautes.append("%s : un worker n'écoute pas la file commun du pool eau" % JOB_WORKERS)
    if not re.search(r'constraint\s*\{\s*attribute\s*=\s*"\$\{meta\.prefect_file\}"\s*operator\s*=\s*"is_set"', job):
        fautes.append("%s : pas de contrainte is_set sur meta.prefect_file (un worker sans file ni limite serait posé "
                      "avant que la meta arrive)" % JOB_WORKERS)
    site = lire(racine, "site.yml")
    m = re.search(r"(?ms)^- name: Jobs Nomad .*?(?=^- name: )", site)
    if not m or "/nomad/jobs/*.nomad.hcl" not in m.group(0) or not re.search(r"nomad,? job,? run,? -detach", m.group(0)):
        fautes.append("site.yml : le play « Jobs Nomad » ne soumet pas tout fichier de nomad/jobs (plan puis run) ; "
                      "le job des workers n'est jamais lancé")
    if "nomad job run" in lire(racine, "roles/nomad/tasks/main.yml"):
        fautes.append("roles/nomad/tasks/main.yml soumet aussi des jobs : deux chemins de soumission, un seul est "
                      "permis (le play « Jobs Nomad »)")
    # 19/12 : une seule source pour prefect_file et prefect_limite, les métadonnées dynamiques du play « Jobs Nomad »
    # (deux sources divergeaient : la tour n'avait pas la meta de config, rôle nomad joué seulement en root).
    if not m or "node meta apply" not in m.group(0):
        fautes.append("site.yml : le play « Jobs Nomad » ne pose pas prefect_file et prefect_limite (nomad node meta apply)")
    for gabarit in ("roles/nomad/templates/nomad.hcl.j2", "roles/portable_windows/templates/nomad.hcl.j2"):
        g = re.sub(r"(?m)^\s*#.*$", "", lire(racine, gabarit))
        if "prefect_file" in g or "prefect_limite" in g:
            fautes.append("%s : meta prefect_file ou prefect_limite écrite aussi dans la config (deux sources)" % gabarit)
    return fautes

PHRASE_F17 = "reprend la mise en service complète de tous les modules confondus dans le bon ordre"


def t_mise_en_service_complete(racine):
    """[R-11] (Ocyan 18/12 18:54Z) : la consigne de mise en service complète, zéro maison, est écrite dans FOCUS.md
    ([F-17], qui remplace le périmètre de [F-12]) et dans RAPPELS.md, chargés par Hermes."""
    fautes = []
    focus = lire(racine, "docs/FOCUS.md")
    for doc in ("docs/FOCUS.md", "docs/RAPPELS.md"):
        if PHRASE_F17 not in lire(racine, doc):
            fautes.append("%s ne cite pas la consigne d'Ocyan du 18/12 18:54Z (« %s »)" % (doc, PHRASE_F17))
    if "[F-17]" not in focus or "Périmètre remplacé le 18/12 18:54Z par [F-17]" not in focus:
        fautes.append("docs/FOCUS.md ne dit pas que [F-17] remplace le périmètre de [F-12]")
    return fautes


PHRASE_F18 = "La charge du CPU de la tour peut monter à 85"
PHRASE_F29 = "on monte la limite permise a 55% pour le vps"
PHRASE_PORTABLES_UBUNTU = "leur plafond CPU est de 90 %"
PLAFONDS_F18 = {"vps": 55, "tour": 85, "portable": 85, "portables_ubuntu": 90}  # VPS 55 % le 19/12 16:37Z, portables Ubuntu 90 % le 19/12 20:40Z


def t_plafonds_eau(racine):
    """[F-18] [R-12] : VPS 55 % max (Ocyan 19/12 16:37Z), tour et portables 85 % max (Ocyan 18/12 19:23Z). Les deux
    consignes sont citées dans FOCUS.md et RAPPELS.md, et le rôle eau porte exactement ces plafonds (eau_plafonds_pct)."""
    fautes = []
    for doc in ("docs/FOCUS.md", "docs/RAPPELS.md"):
        for phrase, quand in ((PHRASE_F18, "18/12 19:23Z"), (PHRASE_F29, "19/12 16:37Z"), (PHRASE_PORTABLES_UBUNTU, "19/12 20:40Z")):
            if phrase not in lire(racine, doc).replace("\n  ", " ").replace("\n   ", " "):
                fautes.append("%s ne cite pas les plafonds d'Ocyan du %s (« %s »)" % (doc, quand, phrase))
    try:
        defauts = yaml.safe_load(lire(racine, "roles/eau/defaults/main.yml")) or {}
    except yaml.YAMLError as e:
        return fautes + ["roles/eau/defaults/main.yml illisible : %s" % e]
    if defauts.get("eau_plafonds_pct") != PLAFONDS_F18:
        fautes.append("roles/eau/defaults/main.yml : eau_plafonds_pct vaut %r, attendu %r"
                      % (defauts.get("eau_plafonds_pct"), PLAFONDS_F18))
    return fautes


MOTS_F30 = "faut que les modules fondateurs qui permettent le bon fonctionnement de n'importe quel système soient capables d'être installés"


def t_socle_d_abord(racine):
    """[F-30] (Ocyan 19/12 19:05Z) : le socle fondateur EN SERVICE passe avant tout module de production ; jamais
    « mesurer les Reels d'abord ». FOCUS.md garde ses mots et [F-17] met le socle en tête ; le plan de production dit
    qu'il vient après le socle."""
    fautes = []
    focus = re.sub(r"\s+", " ", lire(racine, "docs/FOCUS.md"))
    i = focus.find("[F-30]")
    bloc = focus[i:] if i >= 0 else ""
    if MOTS_F30 not in bloc:
        fautes.append("docs/FOCUS.md [F-30] ne garde pas les mots d'Ocyan du 19/12 19:05Z (« %s »)" % MOTS_F30)
    j = focus.find("- [F-17] ")
    if j < 0 or "socle fondateur passe avant tout ([F-30])" not in focus[j:j + 3000]:
        fautes.append("docs/FOCUS.md [F-17] ne met pas le socle fondateur en tête ([F-30])")
    if "[F-30]" not in lire(racine, "docs/PLAN_PRODUCTION.md"):
        fautes.append("docs/PLAN_PRODUCTION.md ne dit pas qu'il vient après le socle fondateur ([F-30])")
    return fautes


MOTS_F31 = "La tour est chez moi et j'ai pas d'hébergeur qui étouffe mon CPU"


def t_tour_sans_limite_vps(racine):
    """[F-31] (Ocyan 19/12 18:37Z) : une limite posée pour le VPS ne s'applique jamais à la tour. Sur la tour : passage
    root sans CPUQuota, Nice 0, classe IO best-effort ; passage utilisateur à Nice 0 et poids CPU 100. FOCUS.md garde
    ses mots."""
    fautes = []
    if MOTS_F31 not in re.sub(r"\s+", " ", lire(racine, "docs/FOCUS.md")):
        fautes.append("docs/FOCUS.md [F-31] ne garde pas les mots d'Ocyan du 19/12 18:37Z (« %s »)" % MOTS_F31)
    tour = yaml.safe_load(lire(racine, "host_vars/tour.yml")) or {}
    for cle, attendu in (("gitops_racine_cpu_max", ""), ("gitops_racine_nice", 0), ("gitops_racine_io_classe", "best-effort")):
        if tour.get(cle) != attendu:
            fautes.append("host_vars/tour.yml : %s vaut %r, attendu %r (limite du VPS copiée sur la tour)"
                          % (cle, tour.get(cle), attendu))
    d = yaml.safe_load(lire(racine, "roles/ansible_pull_tour/defaults/main.yml")) or {}
    if d.get("ansible_pull_tour_nice") != 0 or d.get("ansible_pull_tour_cpu_poids") != 100:
        fautes.append("roles/ansible_pull_tour/defaults/main.yml : passage de la tour pas à Nice 0 et poids CPU 100")
    return fautes


FONDATEURS_F19 = ["Prometheus", "Sloth", "Backstage + Tech Insights"]


def t_fondateurs_d_abord(racine):
    """[F-19] [R-13] (Ocyan 18/12 19:25Z) : les modules fondateurs d'abord, dans l'ordre Prometheus, Sloth, Backstage +
    Tech Insights, écrits dans FOCUS.md (liste numérotée sous [F-19]) et rappelés dans RAPPELS.md."""
    fautes = []
    focus = lire(racine, "docs/FOCUS.md")
    i = focus.find("[F-19]")
    if i < 0:
        return ["docs/FOCUS.md n'a pas de règle [F-19] (modules fondateurs)"]
    bloc = focus[i:]
    positions = []
    for n, nom in enumerate(FONDATEURS_F19, 1):
        marque = "%d. %s" % (n, nom)
        positions.append(bloc.find(marque))
        if marque not in bloc:
            fautes.append("docs/FOCUS.md [F-19] : « %s » absent ou pas à son rang" % marque)
    if not fautes and positions != sorted(positions):
        fautes.append("docs/FOCUS.md [F-19] : les modules fondateurs ne sont pas dans l'ordre %s" % FONDATEURS_F19)
    if "Prometheus, Sloth, Backstage + Tech Insights" not in lire(racine, "docs/RAPPELS.md"):
        fautes.append("docs/RAPPELS.md ne rappelle pas l'ordre des modules fondateurs")
    return fautes


PLAN_F20 = "docs/PLAN_MISE_EN_SERVICE.md"
COMPTEURS_MAISON_F20 = ("A", "B", "C", "D")
SECTIONS_F20 = ("## 7. Capacité mesurée et goulots", "## 9. Décisions qui reviennent à Ocyan")


def t_plan_mise_en_service(racine):
    """[F-20] (Ocyan 18/12 20:40Z et 20:46Z) : le plan de mise en service est cité par FOCUS.md (donc chargé par Hermes),
    il garde les fondateurs dans l'ordre de [F-19], ses 4 compteurs maison avec l'objectif 0, ses goulots chiffrés et les
    décisions qui reviennent à Ocyan."""
    fautes = []
    focus = lire(racine, "docs/FOCUS.md")
    i = focus.find("[F-20]")
    fin = focus.find("\n- [F-", i + 1) if i >= 0 else -1
    if i < 0 or PLAN_F20 not in focus[i:fin if fin > 0 else None]:
        fautes.append("docs/FOCUS.md [F-20] ne cite pas le plan %s" % PLAN_F20)
    if not os.path.isfile(os.path.join(racine, PLAN_F20)):
        return fautes + ["%s absent" % PLAN_F20]
    plan = lire(racine, PLAN_F20)
    if ", ".join(FONDATEURS_F19) not in plan:
        fautes.append("%s ne cite pas les fondateurs dans l'ordre de [F-19] (%s)" % (PLAN_F20, ", ".join(FONDATEURS_F19)))
    for c in COMPTEURS_MAISON_F20:
        if not re.search(r"(?m)^\| %s\. .*\| 0" % c, plan):
            fautes.append("%s : compteur maison %s absent ou sans l'objectif 0" % (PLAN_F20, c))
    for s in SECTIONS_F20:
        if s not in plan:
            fautes.append("%s : section « %s » absente" % (PLAN_F20, s))
    return fautes


ROLES_AVANT_R15 = "ci/regles/roles_avant_r15.txt"
DOSSIER_R15 = "docs/erreurs_connues"


def t_erreurs_connues(racine):
    """[R-15] (Ocyan 18/12 21:21Z) : les pannes connues d'un module sont lues avant de l'installer (base d'erreurs
    connues). RAPPELS.md et la section 5.1 du plan disent la méthode, le modèle existe, et chaque rôle créé après la
    règle a son fichier docs/erreurs_connues/<rôle>.md. Partiel : un module posé dans un rôle existant n'est pas vu."""
    fautes = []
    rappels = lire(racine, "docs/RAPPELS.md")
    if "[R-15]" not in rappels or "docs/erreurs_connues/" not in rappels:
        fautes.append("docs/RAPPELS.md n'a plus la règle [R-15] (pannes connues lues avant d'installer)")
    if "### 5.1 Étape obligatoire avant chaque installation" not in lire(racine, PLAN_F20):
        fautes.append("%s : section 5.1 (pannes connues avant chaque installation) absente" % PLAN_F20)
    if not os.path.isfile(os.path.join(racine, DOSSIER_R15, "MODELE.md")):
        fautes.append("%s/MODELE.md absent" % DOSSIER_R15)
    avant = {l.strip() for l in lire(racine, ROLES_AVANT_R15).splitlines() if l.strip() and not l.startswith("#")}
    for r in sorted(os.listdir(os.path.join(racine, "roles"))):
        if os.path.isdir(os.path.join(racine, "roles", r)) and r not in avant \
                and not os.path.isfile(os.path.join(racine, DOSSIER_R15, r + ".md")):
            fautes.append("rôle %s créé après [R-15] sans %s/%s.md (pannes connues lues avant l'installation)"
                          % (r, DOSSIER_R15, r))
    return fautes



def bloc_r16(racine):
    rappels = lire(racine, "docs/RAPPELS.md")
    i = rappels.find("[R-16]")
    return rappels[i:] if i >= 0 else ""


def t_niveau_mesure_seulement(racine):
    """[R-16] point 1 (Ocyan 18/12 21:31Z) : aucun niveau ni compte rapporté sans le vérificateur indépendant (Sloth,
    Tech Insights), avec sa lecture et son heure ; le chiffre se lit dans Prometheus (empire:module:niveau), le compteur
    maison compte_modules.py étant retiré le 19/12."""
    b = bloc_r16(racine)
    fautes = [] if b else ["docs/RAPPELS.md n'a pas de règle [R-16]"]
    for mot in ("1. Niveau mesuré seulement", "Sloth", "Tech Insights", "sa lecture et son heure", "le chiffre se lit dans Prometheus"):
        if mot not in b:
            fautes.append("docs/RAPPELS.md [R-16] point 1 : « %s » absent" % mot)
    return fautes


def t_cause_verifiee_seulement(racine):
    """[R-16] point 2 : aucune hypothèse envoyée à Ocyan comme cause ; vérifier d'abord (diagnosing-bugs) ou se taire."""
    b = bloc_r16(racine)
    return ["docs/RAPPELS.md [R-16] point 2 : « %s » absent" % m
            for m in ("2. Cause vérifiée seulement", "Vérifier d'abord", "diagnosing-bugs", "ou ne rien dire") if m not in b]


def t_trou_au_plan(racine):
    """[R-16] point 3 : tout trou trouvé entre au plan (section 12, tableau daté avec preuve et module officiel) ;
    point 4 renvoie à [R-15] (pannes connues, docs/erreurs_connues/)."""
    b = bloc_r16(racine)
    fautes = [] if "3. Trou au plan" in b else ["docs/RAPPELS.md [R-16] point 3 absent"]
    if "4. Pannes connues d'abord" not in b or "[R-15]" not in b:
        fautes.append("docs/RAPPELS.md [R-16] point 4 ne renvoie plus à [R-15]")
    plan = lire(racine, PLAN_F20) if os.path.isfile(os.path.join(racine, PLAN_F20)) else ""
    if "## 12. Trous trouvés" not in plan:
        return fautes + ["%s : section « ## 12. Trous trouvés » absente" % PLAN_F20]
    if "| trouvé | trou | preuve | module officiel qui le règle | étape |" not in plan:
        fautes.append("%s section 12 : tableau des trous (trouvé, trou, preuve, module officiel, étape) absent" % PLAN_F20)
    return fautes


MOTS_F21 = "OUI JE DIS OUI"


def t_preuve_chevauche(racine):
    """[F-21] (Ocyan 18/12 21:24Z, décision 1 du plan) : un seul module en travail ; dès qu'il est fini et en preuve, le
    suivant commence ; s'il rate sa preuve, il repasse en tête. FOCUS.md garde ses mots, le plan dit la décision tranchée."""
    fautes = []
    focus = lire(racine, "docs/FOCUS.md")
    i = focus.find("[F-21]")
    bloc = focus[i:].replace("\n  ", " ") if i >= 0 else ""
    if MOTS_F21 not in bloc:
        fautes.append("docs/FOCUS.md [F-21] ne garde pas les mots d'Ocyan du 18/12 21:24Z (« %s »)" % MOTS_F21)
    if "il repasse en tête" not in bloc:
        fautes.append("docs/FOCUS.md [F-21] ne dit pas qu'un module qui rate sa preuve repasse en tête")
    if "Un module à la fois » pendant la fenêtre de preuve : DÉCIDÉ, oui" not in lire(racine, PLAN_F20):
        fautes.append("%s : la décision 1 n'est pas marquée tranchée par Ocyan le 18/12 21:24Z" % PLAN_F20)
    return fautes


def t_objectif_du_jour(racine):
    """[F-24] (Ocyan 19/12 00:32Z et 00:37Z) : objectif figé 24 heures, l'eau EN SERVICE = la charge du VPS répartie ;
    ordre en 3 étapes ; toute PR hors objectif attend ; remarques en liste d'attente ; liste des services à migrer."""
    focus = lire(racine, "docs/FOCUS.md")
    i = focus.find("[F-24]")
    bloc = focus[i:] if i >= 0 else ""
    fautes = [] if bloc else ["docs/FOCUS.md n'a pas la règle [F-24]"]
    for m in ("figé 24 heures", "la charge du VPS répartie", "worker Nomad de la tour", "basculées sur Nomad",
              "ci/regles/hors_nomad_a_migrer.txt", "sous 55 %", "attente-objectif", "attend"):
        if bloc and m not in bloc:
            fautes.append("docs/FOCUS.md [F-24] : « %s » absent" % m)
    if not os.path.isfile(os.path.join(racine, "ci/regles/hors_nomad_a_migrer.txt")):
        fautes.append("ci/regles/hors_nomad_a_migrer.txt absent")
    return fautes


MOTS_F25 = ("c'est fini le 1 par 1", "que ce soit nomade qui gère tout", "0 sur 10",
            "c'est pas des erreurs nouvelles", "c'est lui qui dirige")


def t_parallele_systeme(racine):
    """[F-25] / [R-21] (Ocyan 19/12 02:23Z, 02:24Z, 02:27Z) : fin du 1 par 1, tout ce qui est prêt se fait en parallèle
    sous les plafonds ; Nomad répartit tout, aucune contrainte de job sans sa raison écrite ; 0 passe en échec sur 10 avec
    la base d'erreurs connues lue avant chaque changement."""
    fautes = []
    focus = lire(racine, "docs/FOCUS.md")
    i = focus.find("[F-25]")
    bloc = re.sub(r"\s+", " ", focus[i:]) if i >= 0 else ""
    if not bloc:
        fautes.append("docs/FOCUS.md n'a pas la règle [F-25]")
    for m in MOTS_F25:
        if bloc and m not in bloc:
            fautes.append("docs/FOCUS.md [F-25] : mots d'Ocyan « %s » absents" % m)
    rappels = re.sub(r"\s+", " ", lire(racine, "docs/RAPPELS.md"))
    if "[R-21]" not in rappels:
        fautes.append("docs/RAPPELS.md n'a pas la règle [R-21]")
    elif "Hermes aussi : tout ce qu'il lance passe par Nomad" not in rappels:
        fautes.append("docs/RAPPELS.md [R-21] : Hermes ne passe pas par Nomad pour tout ce qu'il lance (Ocyan 19/12 02:34Z)")
    for chemin in sorted(glob.glob(os.path.join(racine, "nomad/jobs/*.hcl"))):
        lignes = open(chemin, encoding="utf-8").read().split("\n")
        for n, ligne in enumerate(lignes):
            if ligne.strip() == "constraint {" and not (n > 0 and lignes[n - 1].strip().startswith("# contrainte :")):
                fautes.append("%s ligne %d : contrainte de job sans sa raison (« # contrainte : ») [F-25]"
                              % (os.path.relpath(chemin, racine), n + 1))
    if "pannes_connues.py" not in lire(racine, "ci/molecule_lots.sh"):
        fautes.append("ci/molecule_lots.sh n'appelle plus ci/pannes_connues.py (base d'erreurs connues) [F-25]")
    return fautes


def t_source_unique(racine):
    """[F-26] / [R-22] (Ocyan 19/12 03:06Z « plus de contradiction svp ») : une seule source par mesure. Le CPU de chaque
    machine est machine:cpu_travail:pourcent dans Prometheus, lu par la charte (garde_derive), Sloth (slo/eau.yaml) et
    eau_mesure.py (etat/eau.txt) ; aucune configuration ne fait lire un exportateur à côté ; une machine sans mesure
    déclenche l'alerte MachineSansMesure."""
    fautes = []
    serie = "machine:cpu_travail:pourcent"
    conf = lire(racine, "roles/eau/templates/eau.json.j2")
    if "prometheus_api" not in conf or "/metrics" in conf or "eau_machines." in conf:
        fautes.append("roles/eau/templates/eau.json.j2 : eau_mesure.py doit lire Prometheus (prometheus_api), jamais un exportateur")
    if re.search(r"^eau_machines:", lire(racine, "roles/eau/defaults/main.yml"), re.M):
        fautes.append("roles/eau/defaults/main.yml : adresses d'exportateurs (eau_machines) = 2e source de la mesure du CPU")
    if 'REQUETES_PROMETHEUS' not in lire(racine, "roles/eau/files/eau_mesure.py") or \
            '"travail": "%s"' % serie not in lire(racine, "roles/eau/files/eau_mesure.py"):
        fautes.append("roles/eau/files/eau_mesure.py : le travail du CPU n'est pas la série %s" % serie)
    slo = yaml.safe_load(lire(racine, "slo/eau.yaml") or "{}") or {}
    for o in slo.get("slos", []):
        q = ((o.get("sli") or {}).get("raw") or {}).get("error_ratio_query", "")
        if serie not in q or "node_cpu_seconds_total" in q or "windows_cpu_time_seconds_total" in q or "windows_cpu_time_total" in q:
            fautes.append("slo/eau.yaml %s : le SLI ne lit pas la série %s (2e calcul du même chiffre)" % (o.get("name"), serie))
    if "alert: MachineSansMesure" not in lire(racine, "roles/verite/templates/regles_verite.yml.j2"):
        fautes.append("roles/verite/templates/regles_verite.yml.j2 : alerte MachineSansMesure absente")
    for o in (yaml.safe_load(lire(racine, "roles/verite/defaults/main.yml")) or {}).get("verite_objectifs_derive", []):
        if "CPU" in o.get("nom", "") and serie not in o.get("requete", ""):
            fautes.append("roles/verite/defaults/main.yml : objectif « %s » ne lit pas %s" % (o.get("nom"), serie))
    focus = re.sub(r"\s+", " ", lire(racine, "docs/FOCUS.md"))
    if "[F-26]" not in focus or "plus de contradiction svp" not in focus:
        fautes.append("docs/FOCUS.md : règle [F-26] (« plus de contradiction svp ») absente")
    if "[R-22]" not in lire(racine, "docs/RAPPELS.md"):
        fautes.append("docs/RAPPELS.md : règle [R-22] absente")
    return fautes


RE_HORS_VPS = re.compile(r'attribute\s*=\s*"\$\{node\.class\}"\s*\n\s*operator\s*=\s*"!="\s*\n\s*value\s*=\s*"leger"'
                         r'|attribute\s*=\s*"\$\{node\.class\}"\s*\n\s*value\s*=\s*"calcul"'
                         r'|attribute\s*=\s*"\$\{node\.unique\.name\}"\s*\n\s*value\s*=\s*"tour"'
                         r'|attribute\s*=\s*"\$\{meta\.appareil\}"\s*\n\s*value\s*=\s*"tour"')


def t_vps_epargne(racine):
    """[F-18] / [F-25] (19/12 22:24 ET : Sloth placé par Nomad sur le VPS l'a mis à 39.9 %) : tout job Nomad est tenu
    hors du VPS (classe « leger ») par une contrainte, sauf s'il porte une ligne « # vps : <raison> » (job lié à la
    machine elle-même, comme le worker Prefect du VPS ou Trivy qui la scanne)."""
    fautes = []
    for chemin in sorted(glob.glob(os.path.join(racine, "nomad/jobs/*.hcl"))):
        texte = open(chemin, encoding="utf-8").read()
        if RE_HORS_VPS.search(texte) or re.search(r"^# vps : \S", texte, re.M):
            continue
        fautes.append("%s : job sans contrainte hors du VPS ni ligne « # vps : <raison> » (plafond 30 %%, [F-18])"
                      % os.path.relpath(chemin, racine))
    return fautes


HORS_NOMAD_EXCEPTIONS = "ci/regles/hors_nomad_exceptions.txt"
HORS_NOMAD_A_MIGRER = "ci/regles/hors_nomad_a_migrer.txt"
A_MIGRER_MAX = 12  # liste figée le 18/12 (21) ; 17 depuis verite-blackbox, verite-sloth et la preuve de Graphiti, 15 depuis verite-prometheus et verite-alertmanager en jobs Nomad (19/12), 14 depuis l'exporteur de Prefect (20/12), 13 depuis FalkorDB (20/12) ; elle ne peut que descendre
HORS_NOMAD_RECLASSES = "ci/regles/hors_nomad_reclasses.txt"
RECLASSES_MAX = 8  # [R-24] (19/12 03:38Z) : anciennes exceptions officielles reclassées, à passer en jobs ; 8 depuis la porte LiteLLM (21/12) ; elle ne peut que descendre
# [R-24] / [F-27] (Ocyan 19/12 03:38Z « pourquoi TOUT TOUT TOUT n'est pas un job nomad? ») : hors Nomad, seulement le socle
# (ce qui fait tourner Nomad lui-même) et les pièces maison en attente de leur remplaçant (citée par son issue).
CATEGORIES_HORS_NOMAD = ("socle", "maison")
# caddy.service (19/12) : porte publique de Headscale, par laquelle les portables Ubuntu rejoignent le maillage dont
# Nomad dépend (docs/NOMAD_PARTOUT.md, A).
# empire-nomad-batterie/-secteur (22/12, [R-18]/[R-29]) : sur les portables serveurs, vident le client Nomad au
# débranchement (node drain) et le rendent éligible au secteur, sans arrêter l'agent (le votant Raft reste) ; pur Nomad
# natif, remplacent l'ancien nomad-alimentation.sh maison. Un job Nomad ne peut pas se draîner lui-même : c'est du socle.
# empire-nomad-alimentation.service/.timer (01/01) : EliteBook dans WSL2, où ni udev ni ConditionACPower ne marchent ;
# un timer réconcilie l'éligibilité du client selon l'alimentation. Même raison de socle : se drainer soi-même.
RE_SOCLE = re.compile(r"^(nomad\.service|docker\.service|caddy\.service|empire-nomad-(batterie|secteur)\.service|empire-nomad-alimentation\.(service|timer)|empire-gitops(-rapide|-tour|-racine)?\.(service|timer)(\.j2)?)$")
RE_ISSUE = re.compile(r"#\d+")
LOTS_RECLASSES = ("B", "C", "D")
RE_UNITE_FICHIER = re.compile(r"(\.(service|timer)(\.j2)?|^compose[^/]*\.ya?ml(\.j2)?|^docker-compose[^/]*)$")
RE_UNITE_TACHE = re.compile(r"(?:dest: [^ ]*systemd/(?:system|user)/|nom: )([A-Za-z0-9@._-]+\.(?:service|timer))\b")


def unites_hors_nomad(racine):
    """Fichiers d'unité systemd et compose posés par les rôles, et unités écrites par une tâche (copy dest, loop nom)."""
    vu = set()
    for dossier, _, fichiers in os.walk(os.path.join(racine, "roles")):
        for f in fichiers:
            if RE_UNITE_FICHIER.search(f):
                vu.add(os.path.relpath(os.path.join(dossier, f), racine))
        if os.path.basename(dossier) == "tasks":
            for f in fichiers:
                chemin = os.path.relpath(os.path.join(dossier, f), racine)
                for m in RE_UNITE_TACHE.finditer(lire(racine, chemin)):
                    vu.add("%s:%s" % (chemin, m.group(1)))
    return vu


def lignes_liste(racine, chemin):
    return [l.strip() for l in lire(racine, chemin).splitlines() if l.strip() and not l.startswith("#")]


def bloc_r18(racine):
    rappels = lire(racine, "docs/RAPPELS.md")
    i = rappels.find("[R-18] **")
    return rappels[i:].replace("\n   ", " ") if i >= 0 else ""


def t_nomad_par_defaut(racine):
    """[R-18] (Ocyan 18/12 21:42Z, 21:43Z, 21:44Z) : Nomad distribue tout le travail par défaut ; RAPPELS.md garde ses
    mots et les quatre points (job Nomad sans machine imposée, CI qui refuse le reste, Prefect sur Nomad, reprise)."""
    b = bloc_r18(racine)
    mots = ("EN SERVICE de base base base", "c'est nomad qui distribue tout le travail", "checkpoint",
            "comment mettre mettre nomad par défault", "sans machine imposée", HORS_NOMAD_EXCEPTIONS,
            HORS_NOMAD_A_MIGRER, "workers Prefect tournent comme jobs Nomad", "point de reprise")
    return ["docs/RAPPELS.md [R-18] : « %s » absent" % m for m in mots if m not in b]


def t_hors_nomad_exception(racine):
    """[R-18] point 2, resserré par [F-27] [R-24] (Ocyan 19/12 03:38Z) : tout service posé hors Nomad par un rôle est
    du socle (RE_SOCLE) ou une pièce maison qui cite l'issue de son remplaçant, sinon il est dans une liste figée qui
    ne grandit pas (« à migrer » d'avant le 18/12, « reclassés » du 19/12)."""
    fautes = []
    mot = "pourquoi TOUT TOUT TOUT n'est pas un job nomad?"
    if mot not in lire(racine, "docs/FOCUS.md") or "docs/NOMAD_PARTOUT.md" not in lire(racine, "docs/FOCUS.md"):
        fautes.append("docs/FOCUS.md [F-27] : mots d'Ocyan du 19/12 03:38Z ou renvoi à docs/NOMAD_PARTOUT.md absents")
    if "[R-24]" not in lire(racine, "docs/RAPPELS.md") or "TOUT TOUT TOUT" not in lire(racine, "docs/RAPPELS.md"):
        fautes.append("docs/RAPPELS.md [R-24] absent")
    exceptions = {}
    for l in lignes_liste(racine, HORS_NOMAD_EXCEPTIONS):
        parts = [x.strip() for x in l.split("|")]
        if len(parts) != 3 or parts[1] not in CATEGORIES_HORS_NOMAD or not parts[2]:
            fautes.append("%s : « %s » sans catégorie permise (%s) ou sans raison"
                          % (HORS_NOMAD_EXCEPTIONS, l[:80], ", ".join(CATEGORIES_HORS_NOMAD)))
        elif parts[1] == "socle" and not RE_SOCLE.search(parts[0].rsplit("/", 1)[-1].split(":")[-1]):
            fautes.append("%s : « %s » n'est pas du socle (agent Nomad, ansible-pull) ; le déployer comme job Nomad "
                          "([R-24])" % (HORS_NOMAD_EXCEPTIONS, parts[0]))
        elif parts[1] == "maison" and not RE_ISSUE.search(parts[2]):
            fautes.append("%s : pièce maison « %s » sans l'issue de son remplaçant (#N)" % (HORS_NOMAD_EXCEPTIONS, parts[0]))
        exceptions[parts[0]] = l
    reclasses = {}
    for l in lignes_liste(racine, HORS_NOMAD_RECLASSES):
        parts = [x.strip() for x in l.split("|")]
        if len(parts) != 3 or parts[1] not in LOTS_RECLASSES or not parts[2]:
            fautes.append("%s : « %s » sans lot (%s) ou sans job cible" % (HORS_NOMAD_RECLASSES, l[:80], ", ".join(LOTS_RECLASSES)))
        reclasses[parts[0]] = l
    if len(reclasses) > RECLASSES_MAX:
        fautes.append("%s : %d services reclassés, plus que les %d figés le 19/12 ; un nouveau service va dans Nomad"
                      % (HORS_NOMAD_RECLASSES, len(reclasses), RECLASSES_MAX))
    a_migrer = set(lignes_liste(racine, HORS_NOMAD_A_MIGRER))
    if len(a_migrer) > A_MIGRER_MAX:
        fautes.append("%s : %d services « à migrer », plus que les %d figés le 18/12 ; un nouveau service va dans Nomad"
                      % (HORS_NOMAD_A_MIGRER, len(a_migrer), A_MIGRER_MAX))
    for u in sorted(unites_hors_nomad(racine)):
        if u not in exceptions and u not in a_migrer and u not in reclasses:
            fautes.append("%s : service hors Nomad sans exception écrite ; le déployer comme job Nomad "
                          "ou l'écrire dans %s avec sa raison" % (u, HORS_NOMAD_EXCEPTIONS))
    return fautes


SOURCE_PLAFONDS = "roles/eau/defaults/main.yml"
def _taches_a_plat(taches):
    """Tâches d'un fichier de tâches Ansible, blocs, rescue et always déroulés."""
    for t in taches or []:
        if not isinstance(t, dict):
            continue
        yield t
        for cle in ("block", "rescue", "always"):
            yield from _taches_a_plat(t.get(cle))


BASCULE_ATTENTE_MIN_S = 900
def _bascules(racine):
    """(rôle, fichier, tâche d'attente, secondes) pour chaque tâche systemd qui arrête une unité quand une attente
    (until + retries) a réussi : la bascule d'une unité vers le job Nomad qui la remplace."""
    for f in sorted(glob.glob(os.path.join(racine, "roles", "*", "tasks", "*.yml"))):
        try:
            taches = list(_taches_a_plat(yaml.safe_load(open(f, encoding="utf-8"))))
        except yaml.YAMLError:
            continue
        attentes = {}
        for t in taches:
            if t.get("until") and t.get("register"):
                attentes[str(t["register"])] = t
        for t in taches:
            m = None
            for mod in ("ansible.builtin.systemd_service", "ansible.builtin.systemd", "systemd_service", "systemd"):
                if isinstance(t.get(mod), dict):
                    m = t[mod]
            if not m or not (m.get("state") == "stopped" or m.get("masked") is True or m.get("enabled") is False):
                continue
            quand = " ".join(str(x) for x in (t.get("when") if isinstance(t.get("when"), list) else [t.get("when")]))
            for reg, a in attentes.items():
                if re.search(r"\b%s\.status\b" % re.escape(reg), quand) and "== 200" in quand:
                    s = int(a.get("retries", 3)) * int(a.get("delay", 5))
                    yield f.split(os.sep)[-3], f, a, s


def bascules_vues(racine):
    return {r for r, _f, _a, _s in _bascules(racine)}


def t_bascule_attente(racine):
    """[R-20] CAPA du 19/12 15:40Z : le rôle netdata relançait l'ancienne unité après 2 min d'attente du conteneur,
    « au passage suivant » ; le passage root ne rejoue un rôle inchangé que toutes les 6 h, et l'unité a tourné à côté
    du job Nomad. Une bascule d'unité vers un job Nomad attend au moins BASCULE_ATTENTE_MIN_S le conteneur (premier
    démarrage, image tirée sur une machine bridée)."""
    fautes = []
    for _r, f, a, s in _bascules(racine):
        if s < BASCULE_ATTENTE_MIN_S:
            fautes.append("%s : « %s » n'attend que %d s avant de garder l'unité (au moins %d s : le passage root ne "
                          "rejoue un rôle inchangé que toutes les 6 h) [R-20]"
                          % (os.path.relpath(f, racine), a.get("name", "?"), s, BASCULE_ATTENTE_MIN_S))
    return fautes


def t_essai_hote_non_vise(racine):
    """[R-20] CAPA du 19/12 18:30Z : sur portable_linux, le seul rôle root changé (docker_data_root) visait la tour ;
    l'essai à blanc partiel ne jouait aucune tâche pour l'hôte, n'écrivait aucune ligne de bilan, et le script root le
    jugeait « pas propre » à chaque minute : rien appliqué jusqu'au passage complet des 6 h. Tout script de passage qui
    saute des tags doit traiter « aucune tâche pour cet hôte » comme rien à faire, avant de juger l'essai."""
    t = lire(racine, "roles/gitops_racine/templates/empire-gitops-racine.sh.j2")
    i = t.find('aucun_play "$J/essai.log"')
    j = t.find('if ! propre "$J/essai.log"')
    if i < 0 or j < 0 or i > j:
        return ["roles/gitops_racine/templates/empire-gitops-racine.sh.j2 : un essai partiel sans tâche pour l'hôte est "
                "jugé « pas propre » (aucun_play absent avant propre) [R-20]"]
    return []


def t_nomad_journaux_disque(racine):
    """[R-20] CAPA du 19/12 18:59Z : passage de la tour en code 2, « nomad job plan » refuse canari-nomad.nomad.hcl
    (« log storage (100 MB) must be less than requested disk capacity (10 MB) »). Nomad garde par défaut 10 fichiers de
    journal de 10 Mo par tâche. Dans tout groupe qui déclare ephemeral_disk, la place des journaux de chaque tâche
    (max_files x max_file_size) reste sous la taille du disque."""
    def blocs(texte, mot):
        out = []
        for m in re.finditer(r"\b%s\s*(\"[^\"]*\"\s*)?\{" % mot, texte):
            i, prof = m.end(), 1
            while prof:
                prof += {"{": 1, "}": -1}.get(texte[i], 0)
                i += 1
            out.append(texte[m.end():i - 1])
        return out

    def nombre(texte, cle, defaut):
        m = re.search(r"\b%s\s*=\s*(\d+)" % cle, texte)
        return int(m.group(1)) if m else defaut

    fautes = []
    for f in sorted(glob.glob(os.path.join(racine, "nomad", "jobs", "*.hcl"))):
        texte = open(f, encoding="utf-8").read()
        for groupe in blocs(texte, "group"):
            disques = blocs(groupe, "ephemeral_disk")
            if not disques:
                continue
            taille = nombre(disques[0], "size", 300)
            for tache in blocs(groupe, "task"):
                logs = (blocs(tache, "logs") or [""])[0]
                place = nombre(logs, "max_files", 10) * nombre(logs, "max_file_size", 10)
                if place >= taille:
                    fautes.append(f"nomad/jobs/{os.path.basename(f)} : journaux de {place} Mo pour un disque de "
                                  f"{taille} Mo, refusé par Nomad [R-20]")
    return fautes


def t_dossier_systemd_cree(racine):
    """[R-20] CAPA du 19/12 21:30Z : sur portable1 neuf, « Destination directory /etc/systemd/logind.conf.d does not exist »
    (rôle alimentation_portable) ; même classe que caddy.service.d et nomad.service.d le même jour. systemd et les
    paquets ne créent pas les dossiers de compléments (*.d) sous /etc/systemd, et copy ou template ne créent pas le
    dossier parent. Tout fichier posé dans un tel dossier exige une tâche file state: directory de ce dossier, avant,
    dans le même fichier de tâches."""
    fautes = []
    for f in sorted(glob.glob(os.path.join(racine, "roles", "*", "tasks", "*.yml"))):
        try:
            taches = list(_taches_a_plat(yaml.safe_load(open(f, encoding="utf-8"))))
        except yaml.YAMLError:
            continue
        crees = set()
        for t in taches:
            for mod in ("ansible.builtin.file", "file"):
                m = t.get(mod)
                if isinstance(m, dict) and m.get("state") == "directory":
                    crees.add(str(m.get("path", "")).rstrip("/"))
            for mod in ("ansible.builtin.template", "ansible.builtin.copy", "template", "copy"):
                m = t.get(mod)
                if not isinstance(m, dict):
                    continue
                parent = str(m.get("dest", "")).rsplit("/", 1)[0]
                if parent.startswith("/etc/systemd/") and parent.endswith(".d") and parent not in crees:
                    fautes.append("%s : « %s » écrit dans %s sans tâche file state: directory avant (copy et template "
                                  "ne créent pas le dossier parent) [R-20]" % (os.path.relpath(f, racine),
                                                                              t.get("name", "?"), parent))
    return fautes


def t_connexion_jamais_en_extra_vars(racine):
    """[R-20] CAPA du 19/12 22:52Z : « -e ansible_host=192.168.0.98 » donné pour portable2 a redirigé aussi la tâche
    déléguée au VPS (slurp de la clé Headscale, delegate_to: vps) vers portable2 : une variable de la ligne de commande
    (-e, --extra-vars) s'impose à tous les hôtes, délégation comprise. Aucune commande écrite dans le dépôt (documents,
    scripts, gabarits, workflows) ne passe ansible_host, ansible_user ou ansible_port par -e : ils vont dans host_vars."""
    motif = re.compile(r"(?:\s-e\s+|--extra-vars[ =]+)['\"]?ansible_(?:host|user|port|ssh_host)=")
    fautes = []
    for motif_glob in ("**/*.md", "**/*.sh", "**/*.j2", ".github/workflows/*.yml"):
        for f in sorted(glob.glob(os.path.join(racine, motif_glob), recursive=True)):
            if "/.git/" in f or "/node_modules/" in f:
                continue
            try:
                texte = open(f, encoding="utf-8").read()
            except (UnicodeDecodeError, OSError):
                continue
            for n, ligne in enumerate(texte.splitlines(), 1):
                if motif.search(ligne):
                    fautes.append("%s:%d : variable de connexion passée par -e, elle s'impose aussi aux hôtes délégués "
                                  "(delegate_to) ; la mettre dans host_vars [R-20]" % (os.path.relpath(f, racine), n))
    return fautes


def t_masque_unite_posee(racine):
    """[R-20] CAPA du 19/12 07:44Z : systemd masque une unité par un lien vers /dev/null dans /etc/systemd/system ; une
    unité que le rôle pose lui-même dans /etc/systemd/system ne peut pas être masquée (« File ... already exists ») et
    le passage root échoue. Une unité posée par un rôle se désactive (enabled: false) et s'arrête, jamais masked."""
    fautes = []
    for f in sorted(glob.glob(os.path.join(racine, "roles", "*", "tasks", "*.yml"))):
        try:
            taches = list(_taches_a_plat(yaml.safe_load(open(f, encoding="utf-8"))))
        except yaml.YAMLError:
            continue
        posees = set()
        for t in taches:
            for mod in ("ansible.builtin.template", "ansible.builtin.copy", "template", "copy"):
                dest = str((t.get(mod) or {}).get("dest", "")) if isinstance(t.get(mod), dict) else ""
                if dest.startswith("/etc/systemd/system/") and dest.count("/") == 4:
                    posees.add(dest.rsplit("/", 1)[1])
        for t in taches:
            for mod in ("ansible.builtin.systemd_service", "ansible.builtin.systemd", "systemd_service", "systemd"):
                m = t.get(mod)
                if isinstance(m, dict) and m.get("masked") is True and str(m.get("name", "")) in posees:
                    fautes.append("%s : « %s » masque %s, que le rôle pose dans /etc/systemd/system (systemd refuse : "
                                  "désactiver et arrêter, jamais masquer) [R-20]"
                                  % (os.path.relpath(f, racine), t.get("name", "?"), m.get("name")))
    return fautes


def t_archive_racine_sans_initd(racine):
    """[R-20] CAPA du 19/12 08:07Z : une archive de build extraite à la racine (/) a posé /etc/init.d/bpftune, script
    OpenRC qu'update-rc.d refuse ; systemctl enable échoue et le passage root s'arrête. Toute archive extraite à la
    racine exclut les scripts d'init de /etc/init.d : sur nos Ubuntu, seul systemd démarre les services."""
    fautes = []
    for f in sorted(glob.glob(os.path.join(racine, "roles", "*", "tasks", "*.yml"))):
        try:
            taches = list(_taches_a_plat(yaml.safe_load(open(f, encoding="utf-8"))))
        except yaml.YAMLError:
            continue
        for t in taches:
            for mod in ("ansible.builtin.unarchive", "unarchive"):
                m = t.get(mod)
                if isinstance(m, dict) and str(m.get("dest", "")).rstrip("/") == "":
                    exclus = m.get("exclude") or []
                    if not any(str(e).startswith("etc/init.d") for e in exclus):
                        fautes.append("%s : « %s » extrait une archive à la racine sans exclure etc/init.d [R-20]"
                                      % (os.path.relpath(f, racine), t.get("name", "?")))
    return fautes


def t_sli_sans_trafic(racine):
    """[R-20] CAPA du 19/12 10:17Z : budget d'erreur « nan % » pour quatre objectifs. Une fenêtre de 5 min sans aucun
    événement divise 0 par 0 ; Sloth fait la moyenne sur 30 j des fenêtres de 5 min, un seul NaN empoisonne le budget
    pendant 30 j (slok/sloth #231, #657). Tout total compté par increase() ou rate() finit par « > 0 » : la fenêtre
    vide n'a pas de mesure, jamais un NaN, jamais un 0 % d'erreur inventé (règle 3 de la charte)."""
    fautes = []
    for f in sorted(glob.glob(os.path.join(racine, "slo", "*.yaml"))):
        try:
            spec = yaml.safe_load(open(f, encoding="utf-8")) or {}
        except yaml.YAMLError:
            continue
        for slo in spec.get("slos") or []:
            total = str(((slo.get("sli") or {}).get("events") or {}).get("total_query", ""))
            if ("increase(" in total or "rate(" in total) and not total.strip().endswith("> 0"):
                fautes.append("%s : objectif « %s », total sans « > 0 » : une fenêtre sans événement donne un NaN qui "
                              "empoisonne le budget sur 30 j [R-20]" % (os.path.relpath(f, racine), slo.get("name")))
    return fautes


def t_ntfy_message_borne(racine):
    """[R-20] CAPA du 19/12 10:46Z : 28 envois d'Alertmanager refusés par ntfy, code 40041 (message trop long une fois
    le modèle « alertmanager » appliqué, limite de 4096 octets). Tout récepteur ntfy d'Alertmanager borne le nombre
    d'alertes par message (max_alerts, réglage officiel), entre 1 et 5."""
    texte = lire(racine, "roles/verite/templates/alertmanager.yml.j2")
    defauts = yaml.safe_load(lire(racine, "roles/verite/defaults/main.yml")) or {}
    fautes = []
    for bloc in re.findall(r"- url: \"[^\"]*template=alertmanager\"\n((?:        .*\n)+)", texte):
        if "max_alerts: {{ verite_ntfy_max_alertes }}" not in bloc:
            fautes.append("alertmanager.yml.j2 : récepteur ntfy sans max_alerts (code 40041 de ntfy) [R-20]")
    n = defauts.get("verite_ntfy_max_alertes")
    if not isinstance(n, int) or not 1 <= n <= 5:
        fautes.append("roles/verite/defaults/main.yml : verite_ntfy_max_alertes doit valoir de 1 à 5 [R-20]")
    if "template=alertmanager" not in texte:
        fautes.append("alertmanager.yml.j2 : récepteur ntfy introuvable")
    return fautes


def t_nomad_serveurs_impair(racine):
    """Ocyan 19/12 04:39Z, « un serveur nomade par appareil » : un seul cluster Nomad. Doc officielle (Consensus
    Protocol) : 2 serveurs ne tolèrent aucune panne et demandent les deux pour le quorum, pire qu'un seul ; 4 n'en
    tolèrent pas plus que 3. Le groupe nomad_serveurs de l'inventaire a donc toujours un nombre impair de serveurs."""
    inv = yaml.safe_load(lire(racine, "inventory/hosts.yml")) or {}
    serveurs = list((((inv.get("all") or {}).get("children") or {}).get("nomad_serveurs") or {}).get("hosts") or {})
    if not serveurs:
        return ["inventory/hosts.yml : aucun serveur Nomad (groupe nomad_serveurs)"]
    if len(serveurs) % 2 == 0:
        return ["inventory/hosts.yml : %d serveurs Nomad (%s), nombre pair ; il faut un nombre impair (1, 3, 5) pour "
                "tolérer une panne sans perdre le quorum" % (len(serveurs), ", ".join(serveurs))]
    return []



def t_nomad_reglages(racine):
    """[R-18] point 1 : le rôle nomad impose spread par l'API à chaque passage (default_scheduler_config n'est lu qu'au
    premier démarrage du cluster) et réserve le CPU depuis la puissance mesurée par Nomad, selon les plafonds lus dans
    leur seule source (eau_plafonds_pct, [F-26]), jamais recopiés."""
    fautes = []
    taches = lire(racine, "roles/nomad/tasks/main.yml")
    for m in ("/v1/operator/scheduler/configuration", "-scheduler-algorithm=spread", "-memory-oversubscription=true",
              "cpu.totalcompute"):
        if m not in taches:
            fautes.append("roles/nomad/tasks/main.yml : « %s » absent (spread imposé par l'API, puissance mesurée)" % m)
    if "nomad_cpu_reserve_mesuree" not in lire(racine, "roles/nomad/templates/nomad.hcl.j2"):
        fautes.append("roles/nomad/templates/nomad.hcl.j2 : la réservation CPU ne vient pas de la puissance mesurée")
    return fautes


RE_PLAFOND_ECRIT = re.compile(r"(?m)^\s*(?:[a-z_]*plafond[a-z_]*|vps|tour|portable):\s*\d+\s*$")
DEFAUTS_PLAFONDS_LUS = ("roles/nomad/defaults/main.yml", "roles/portable_windows/defaults/main.yml")
RE_CLIENT = re.compile(r"(?m)^client\s*\{")
RE_RESERVE_CPU = re.compile(r"(?ms)^\s*reserved\s*\{[^}]*?^\s*cpu\s*=\s*\{\{\s*([a-z_]+_cpu_reserve_mesuree)\b")


def t_nomad_reserve(racine):
    """Ocyan 19/12 03:26Z « c'est pas gitops qui devrait dire à Nomad de replacer son travail. Nomad, il devrait être
    autonome. Puis respecter les limites » : chaque config de client Nomad (roles/*/templates/nomad.hcl.j2 avec un bloc
    client) a un bloc reserved dont le CPU vient de la puissance mesurée par Nomad x (100 - plafond) %, pour que Nomad
    n'alloue jamais plus que le plafond de la machine ; les plafonds y sont lus dans leur seule source
    (roles/eau/defaults/main.yml, [F-26]), jamais écrits une seconde fois."""
    fautes = []
    gabarits = sorted(glob.glob(os.path.join(racine, "roles/*/templates/nomad.hcl.j2")))
    if not gabarits:
        return ["aucune config de client Nomad (roles/*/templates/nomad.hcl.j2)"]
    for g in gabarits:
        texte = open(g, encoding="utf-8").read()
        if not RE_CLIENT.search(texte):
            continue
        if not RE_RESERVE_CPU.search(texte):
            fautes.append("%s : client Nomad sans bloc reserved { cpu = <puissance mesurée x (100 - plafond) %%> } ; "
                          "Nomad pourrait allouer toute la machine au-delà de son plafond" % os.path.relpath(g, racine))
    for d in DEFAUTS_PLAFONDS_LUS:
        texte = lire(racine, d)
        if SOURCE_PLAFONDS not in texte or "eau_plafonds_pct" not in texte:
            fautes.append("%s : plafonds pas lus dans %s (eau_plafonds_pct, une seule source)" % (d, SOURCE_PLAFONDS))
        for m in RE_PLAFOND_ECRIT.finditer(texte):
            fautes.append("%s : plafond écrit une seconde fois (« %s ») ; le lire dans %s"
                          % (d, m.group(0).strip(), SOURCE_PLAFONDS))
    return fautes


def t_portable_pause(racine):
    """[R-18] (Ocyan 18/12 21:51Z) : le portable est dans le groupe « default », sa réservation CPU suit le plafond de
    85 % mesuré par Nomad, et il est mis en pause au débranchement (drain -enable) puis repris au rebranchement
    (drain -disable), sur l'événement 105 de Kernel-Power ; l'agent n'est plus tué sur batterie."""
    fautes = []
    gabarit = lire(racine, "roles/portable_windows/templates/nomad.hcl.j2")
    if not re.search(r'(?m)^\s*node_pool\s*=\s*"default"', gabarit):
        fautes.append("portable_windows nomad.hcl.j2 : le portable n'est pas dans le groupe « default » ; un travail "
                      "sans machine imposée ne l'atteint pas")
    if "portable_cpu_reserve_mesuree" not in gabarit:
        fautes.append("portable_windows nomad.hcl.j2 : réservation CPU absente (plafond 85 %)")
    if "eau_plafonds_pct.portable" not in lire(racine, "roles/portable_windows/defaults/main.yml"):
        fautes.append("portable_windows defaults : plafond du portable pas lu dans eau_plafonds_pct (portable_plafond_cpu)")
    taches = lire(racine, "roles/portable_windows/tasks/main.yml")
    if "node drain -self -enable" not in taches or "AcOnline" not in taches:
        fautes.append("portable_windows : pause au débranchement absente (drain -enable sur l'événement 105, AcOnline)")
    if "node drain -self -disable" not in taches:
        fautes.append("portable_windows : reprise au rebranchement absente (drain -disable)")
    i = taches.find("name: EmpireIA-Nomad\n")
    if i < 0 or "stop_if_going_on_batteries: false" not in taches[i:i + 1500]:
        fautes.append("portable_windows : l'agent Nomad est encore tué sur batterie (stop_if_going_on_batteries)")
    return fautes


MOTS_F22 = "mature et compétent"
EXTENSIONS_F22 = ("flux_reel.py", "controle_visages.py", "empire-garde-sortie", "Tech Insights")


def t_rien_de_maison(racine):
    """[F-22] (Ocyan 18/12 21:34Z et 21:36Z) : pendant la construction, rien de ce qu'on a écrit nous-mêmes ne fait de
    travail. FOCUS.md garde la décision avec ses mots ; le plan garde la définition (section 6) et le remplaçant de
    chacune des 4 extensions (section 6.5). Partiel : le compte des scripts est le test pieces_depot_listees."""
    fautes = []
    focus = lire(racine, "docs/FOCUS.md")
    i = focus.find("[F-22]")
    if i < 0 or MOTS_F22 not in focus[i:]:
        fautes.append("docs/FOCUS.md n'a plus la décision [F-22] (rien de maison pendant la construction)")
    plan = lire(racine, PLAN_F20)
    if "**maison :**" not in plan or "**pas maison," not in plan:
        fautes.append("%s : la définition du maison (section 6) est absente" % PLAN_F20)
    j = plan.find("### 6.5 ")
    if j < 0:
        fautes.append("%s : section 6.5 (les 4 extensions et leur remplaçant) absente" % PLAN_F20)
    else:
        bloc = plan[j:plan.find("\n## ", j)]
        for x in EXTENSIONS_F22:
            if x not in bloc:
                fautes.append("%s section 6.5 : l'extension %s n'a plus de remplaçant écrit" % (PLAN_F20, x))
    return fautes


DOSSIER_R16 = "docs/fonctionnalites"
CARTES_R16 = ("prefect", "prometheus", "backstage", "hermes-agent", "mediapipe")
SECTIONS_R16 = ("Version figée", "Sources lues", "## Fonctionnalités", "## Ce que ce module ne fait pas")


def t_carte_fonctionnalites(racine):
    """[R-17] (Ocyan 18/12 21:37Z) : chaque module a sa carte des fonctionnalités, lue avant de chercher un nouveau
    module ou de déclarer un trou. RAPPELS.md et la section 5.3 du plan disent la règle, le modèle existe, chaque carte
    a sa version figée, ses sources lues et ses sections, et les 5 premières cartes existent. Partiel : on ne vérifie
    pas qu'une carte liste toutes les fonctionnalités du module."""
    fautes = []
    rappels = lire(racine, "docs/RAPPELS.md")
    if "[R-17]" not in rappels or DOSSIER_R16 + "/" not in rappels:
        fautes.append("docs/RAPPELS.md n'a plus la règle [R-17] (carte des fonctionnalités)")
    if "### 5.3 La carte des fonctionnalités" not in lire(racine, PLAN_F20):
        fautes.append("%s : section 5.3 (carte des fonctionnalités) absente" % PLAN_F20)
    dossier = os.path.join(racine, DOSSIER_R16)
    if not os.path.isfile(os.path.join(dossier, "MODELE.md")):
        return fautes + ["%s/MODELE.md absent" % DOSSIER_R16]
    for c in CARTES_R16:
        if not os.path.isfile(os.path.join(dossier, c + ".md")):
            fautes.append("%s/%s.md absent (carte des fonctionnalités)" % (DOSSIER_R16, c))
    for f in sorted(os.listdir(dossier)):
        if f.endswith(".md") and f != "MODELE.md":
            texte = lire(racine, DOSSIER_R16 + "/" + f)
            for s in SECTIONS_R16:
                if s not in texte:
                    fautes.append("%s/%s : « %s » absent" % (DOSSIER_R16, f, s))
    return fautes


MOTS_F23 = ("arrêter d'y revenir", "agentgateway devant", "LiteLLM derrière")


def t_porte_llm_unique(racine):
    """[F-23] (Ocyan 18/12 22:02Z, décision 3 du plan) : chaque appel de modèle passe par agentgateway devant, LiteLLM
    derrière ; les autres passerelles sont écartées et la décision ne se repose pas. FOCUS.md garde ses mots, le plan
    la marque tranchée."""
    fautes = []
    focus = lire(racine, "docs/FOCUS.md")
    i = focus.find("[F-23]")
    bloc = focus[i:].replace("\n  ", " ") if i >= 0 else ""
    for m in MOTS_F23:
        if m not in bloc:
            fautes.append("docs/FOCUS.md [F-23] ne garde pas la décision 3 (« %s » absent)" % m)
    if "La porte LLM unique : DÉCIDÉ, agentgateway devant, LiteLLM derrière" not in lire(racine, PLAN_F20):
        fautes.append("%s : la décision 3 n'est pas marquée tranchée par Ocyan le 18/12 22:02Z" % PLAN_F20)
    return fautes


REGISTRE_R19 = "docs/REGISTRE_MODULES.md"
TITRE_R19 = "## Fonctions payantes (open core)"
ENTETE_R19 = ("| module | ligne du registre | dépôt | édition payante | fonctions réservées à la version payante "
              "| remplaçant officiel libre | source lue (date) |")
SOCLE_R19 = ("HashiCorp Nomad", "Prefect", "Prometheus", "Alertmanager", "Sloth", "Backstage", "Langfuse", "LiteLLM",
             "Gatus", "Netdata", "Falco", "Headscale", "ntfy", "Ansible")


def t_fonctions_payantes(racine):
    """[R-19] (Ocyan 18/12 21:56Z, issue #187) : chaque module dit ce que sa version payante réserve et le module
    officiel libre qui le remplace. RAPPELS.md garde ses mots ; le registre a sa section et son tableau ; chaque module
    du socle et des fondateurs a sa ligne, avec l'édition payante, les fonctions réservées et la source remplies.
    Partiel : on ne vérifie pas que la liste des fonctions payantes est complète."""
    fautes = []
    rappels = lire(racine, "docs/RAPPELS.md")
    i = rappels.find("[R-19]")
    if i < 0 or "enshittification" not in rappels[i:] or "Fonctions payantes (open core)" not in rappels[i:]:
        fautes.append("docs/RAPPELS.md n'a plus la règle [R-19] avec les mots d'Ocyan du 18/12 21:56Z")
    registre = lire(racine, REGISTRE_R19)
    a = registre.find(TITRE_R19)
    if a < 0:
        return fautes + ["%s : section « %s » absente" % (REGISTRE_R19, TITRE_R19)]
    b = registre.find("\n## ", a + 1)
    section = registre[a:b if b > 0 else len(registre)]
    if ENTETE_R19 not in section:
        fautes.append("%s : tableau des fonctions payantes (7 colonnes) absent" % REGISTRE_R19)
    lignes = {}
    for l in section.splitlines():
        cellules = [c.strip() for c in l.strip().strip("|").split("|")]
        if l.startswith("| ") and len(cellules) == 7 and cellules[1].isdigit():
            lignes[cellules[0]] = cellules
    for m in SOCLE_R19:
        trouve = [c for nom, c in lignes.items() if nom.startswith(m)]
        if not trouve:
            fautes.append("%s : %s n'a pas de ligne dans les fonctions payantes" % (REGISTRE_R19, m))
            continue
        c = trouve[0]
        for k, quoi in ((3, "édition payante"), (4, "fonctions réservées"), (5, "remplaçant"), (6, "source lue")):
            if not c[k]:
                fautes.append("%s : ligne %s, case « %s » vide" % (REGISTRE_R19, m, quoi))
    return fautes


CAPA = "docs/CAPA.md"
MOLECULE_A_COUVRIR = "ci/regles/molecule_a_couvrir.txt"
MOLECULE_A_COUVRIR_MAX = 27  # taille de la liste figée le 18/12 ; elle ne peut que descendre
PHRASE_R20 = "faut pas que ça soit à chaque fois du cas par cas"


def t_capa_classe(racine):
    """[R-20] (Ocyan 18/12 22:24Z) : RAPPELS.md garde ses mots, et chaque erreur de docs/CAPA.md nomme une garde de
    classe qui existe (un identifiant de test de ce fichier). Partiel : qu'une garde bloque vraiment toute sa classe
    est jugé à la revue, pas ici."""
    fautes = []
    rappels = lire(racine, "docs/RAPPELS.md").replace("\n   ", " ")
    if "[R-20]" not in rappels or PHRASE_R20 not in rappels:
        fautes.append("docs/RAPPELS.md n'a pas la règle [R-20] avec les mots d'Ocyan (« %s »)" % PHRASE_R20)
    capa = lire(racine, CAPA)
    if not capa:
        return fautes + ["%s absent : aucune erreur n'a sa garde de classe" % CAPA]
    lignes = [l for l in capa.splitlines() if re.match(r"^\| \d{4}-\d{2}-\d{2} \|", l)]
    if not lignes:
        fautes.append("%s : aucune erreur écrite" % CAPA)
    for l in lignes:
        cases = [c.strip() for c in l.strip("|").split("|")]
        if len(cases) != 5:
            fautes.append("%s : ligne mal formée (%s)" % (CAPA, l[:60]))
        elif cases[3] not in TESTS:
            fautes.append("%s : garde de classe « %s » inexistante dans ci/regles/regles.py" % (CAPA, cases[3]))
    return fautes


def t_molecule_couverture(racine):
    """[R-20] classe « code jamais joué pour de vrai » : tout rôle est dans Molecule (converge.yml et lots.json,
    séquence complète syntax, check, converge, idempotence, verify), sauf la liste figée qui ne peut que descendre."""
    fautes = []
    try:
        lots = json.loads(lire(racine, "molecule/default/lots.json") or "{}")
    except ValueError as e:
        return ["molecule/default/lots.json illisible : %s" % e]
    couverts = {r for l in (lots.get("lots") or {}).values() for r in l.get("roles", [])}
    sequence = lire(racine, "molecule/default/molecule.yml")
    for etape in ("syntax", "check", "converge", "idempotence", "verify"):
        if not re.search(r"(?m)^\s+- %s\b" % etape, sequence):
            fautes.append("molecule/default/molecule.yml : étape %s absente de la séquence" % etape)
    a_couvrir = [l.strip() for l in lire(racine, MOLECULE_A_COUVRIR).splitlines()
                 if l.strip() and not l.startswith("#")]
    if len(a_couvrir) > MOLECULE_A_COUVRIR_MAX:
        fautes.append("%s : %d rôles, plus que %d ; la liste ne peut que descendre"
                      % (MOLECULE_A_COUVRIR, len(a_couvrir), MOLECULE_A_COUVRIR_MAX))
    for r in sorted(os.listdir(os.path.join(racine, "roles"))):
        if os.path.isdir(os.path.join(racine, "roles", r)) and r not in couverts and r not in a_couvrir:
            fautes.append("rôle %s jamais joué par Molecule (ni dans lots.json ni dans la liste figée)" % r)
    return fautes

def rendre_niveaux(racine):
    """Règles des niveaux rendues comme Ansible les rend (trim_blocks) depuis les fiches de docs/SLO_MODULES.json."""
    import jinja2
    fiches = json.loads(lire(racine, "docs/SLO_MODULES.json"))["modules"]
    gabarit = lire(racine, "roles/verite/templates/regles_niveaux.yml.j2")
    return fiches, yaml.safe_load(jinja2.Environment(trim_blocks=True).from_string(gabarit).render(verite_fiches=fiches))


def t_charte_v2(racine):
    """[R-24] (Ocyan 19/12 03:51Z « les valeurs EN SERVICE ne doivent pas être écrite par personne… la mention doit
    changer en un clin d'oeil », 03:52Z « il faut la définir proprement ») : charte v2, règles 1 à 10 de
    docs/CHARTE_STATUTS.md. Le calcul lui-même est testé par promtool (outils/tests_prometheus/niveaux.yml)."""
    fautes = []
    if not os.path.exists(os.path.join(racine, "roles/verite/templates/regles_niveaux.yml.j2")):
        return ["roles/verite/templates/regles_niveaux.yml.j2 absent : aucun niveau calculé par Prometheus (règle 1)"]
    fiches, rendu = rendre_niveaux(racine)
    regles = [r for g in rendu["groups"] for r in g["rules"]]
    groupes = {g["name"]: g for g in rendu["groups"]}
    # Règle 1 : une règle d'enregistrement par module décidé, évaluée toutes les 30 s, chargée par Prometheus.
    if (groupes.get("niveaux") or {}).get("interval") != "30s":
        fautes.append("règle 1 : le groupe niveaux n'est pas évalué toutes les 30 s")
    decides = {str(m["numero"]) for m in fiches if m["decision"] == "décidé" and "retire" not in m}
    calcules = [r["labels"]["numero"] for r in regles if r.get("record") == "empire:module:niveau"]
    if sorted(calcules) != sorted(decides):
        fautes.append("règle 1 : %d modules décidés, %d niveaux calculés" % (len(decides), len(calcules)))
    if "regles/niveaux.yml" not in lire(racine, "roles/verite/templates/prometheus.yml.j2"):
        fautes.append("règle 1 : prometheus.yml ne charge pas regles/niveaux.yml")
    if "regles_niveaux.yml.j2" not in lire(racine, "roles/verite/tasks/main.yml"):
        fautes.append("règle 1 : le rôle verite ne pose pas regles/niveaux.yml")
    for m in fiches:
        p = m.get("preuve")
        if not p:
            continue
        n = m["numero"]
        textes = json.dumps(p, ensure_ascii=False)
        # Règle 2 : EN SERVICE seulement par un objectif de Sloth (sortie du travail), jamais par up ou un 200.
        t_ = p.get("travail", {})
        if not ("sloth" in t_ or "a_poser" in t_):
            fautes.append("règle 2 : module %s, preuve travail hors objectif de Sloth" % n)
        # Règle 3 : jamais vrai par défaut.
        if re.search(r"or\s+(on\s*\(\s*\)\s*)?vector\(\s*1\s*\)", textes):
            fautes.append("règle 3 : module %s, preuve vraie par défaut (or vector(1))" % n)
        # Règle 4 : copies attendues.
        if not isinstance(p.get("copies", 1), int) or p.get("copies", 1) < 1:
            fautes.append("règle 4 : module %s, copies attendues absentes ou nulles" % n)
        # Règle 9 : preuve nommée, jamais par ressemblance de nom.
        if "=~" in textes:
            fautes.append("règle 9 : module %s, preuve trouvée par ressemblance de nom (=~)" % n)
        # Règle 10 : installé et démarré en continu (Nomad ou mesure Prometheus), jamais osquery.
        for etape in ("installe", "demarre"):
            e = p.get(etape, {})
            # Une requête osquery (clé osquery ou SQL), pas le nom d'une sonde Gatus qui contient le mot.
            if not ({"nomad", "promql", "sans_objet"} & set(e)) or "osquery" in e or "SELECT " in json.dumps(e):
                fautes.append("règle 10 : module %s, preuve %s ni Nomad ni Prometheus" % (n, etape))
        if "sans_objet" in p.get("repond", {"sans_objet": 1}):
            fautes.append("règle 3 : module %s, preuve repond absente ou sans objet" % n)
        if "sans_objet" in p.get("canari", {}) and m["type"] != "cadencé":
            fautes.append("règle 2 : module %s (%s), canari sans objet hors cadencé" % (n, m["type"]))
    # Les preuves 5 (5t et 5c) et 4.5 (4.5t et 5c, Ocyan 19/12 22:26Z) composent des preuves qui ont chacune leur repli.
    for r in regles:
        if r.get("record") == "empire:preuve:ok" and r["labels"]["niveau"] not in ("5", "4.5") and "or on() (0 *" not in r["expr"]:
            fautes.append("règle 3 : preuve %s/%s sans repli illisible" % (r["labels"]["numero"], r["labels"]["niveau"]))
    # Règle 5 : un module retiré sort du calcul.
    # Règle 6 : remontée sur une fenêtre entière, descente alertée au même cycle.
    if not any(r.get("record") == "empire:preuve:stable" and "min_over_time" in r["expr"] for r in regles):
        fautes.append("règle 6 : aucune remontée sur fenêtre (empire:preuve:stable)")
    if not any(r.get("alert") == "ModuleDescend" for r in (groupes.get("niveaux") or {}).get("rules", [])):
        fautes.append("règle 6 : alerte ModuleDescend absente du groupe niveaux")
    charte = re.sub(r"\s+", " ", lire(racine, "docs/CHARTE_STATUTS.md"))
    # Règle 7 et 8 : la charte le dit ; chaque niveau a sa preuve et son exemple.
    for mot in ("Aucun niveau n'est écrit dans le dépôt", "ILLISIBLE", "RETIRÉ", "jamais trouvée par ressemblance de nom",
                "les valeurs EN SERVICE ne doivent pas être écrite par personne"):
        if mot not in charte:
            fautes.append("docs/CHARTE_STATUTS.md : « %s » absent" % mot)
    niveaux = charte[charte.find("## Les niveaux"):charte.find("Hors échelle")]
    for i, nom in enumerate(("DÉCIDÉ", "INSTALLÉ", "DÉMARRÉ", "RÉPOND", "EN SERVICE"), 1):
        bloc = niveaux[niveaux.find("%d. %s" % (i, nom)):]
        bloc = bloc[:bloc.find("%d. " % (i + 1))] if i < 5 else bloc
        if "Preuve" not in bloc or "Exemple" not in bloc:
            fautes.append("règle 8 : niveau %s sans sa preuve ou son exemple" % nom)
    if "les valeurs EN SERVICE ne doivent pas être écrite par personne" not in re.sub(r"\s+", " ", lire(racine, "docs/RAPPELS.md")):
        fautes.append("docs/RAPPELS.md : règle [R-24] (mots d'Ocyan du 19/12 03:51Z) absente")
    return fautes + pousse_en_service(racine, fiches, regles, charte)


def rendre_alertmanager(racine):
    """alertmanager.yml rendu comme Ansible le rend, avec ntfy et Hermes branchés (toutes les routes présentes)."""
    import jinja2
    gabarit = lire(racine, "roles/verite/templates/alertmanager.yml.j2")
    return yaml.safe_load(jinja2.Environment(trim_blocks=True).from_string(gabarit).render(
        verite_ntfy={"url": "http://n", "topic": "t", "user": "", "mdp": ""}, verite_ntfy_tour="http://n",
        verite_hermes_webhook_jeton="j", verite_hermes_webhook_url="http://h", verite_issues_port=9096,
        verite_issues_depot="o/r"))


def pousse_en_service(racine, fiches, regles, charte):
    """Règle 11 de la charte (Ocyan 19/12 06:14Z « en service, c'est le seul moment où est-ce qu'on arrête de pousser
    un module ») : tout module décidé sous EN SERVICE a son issue, ouverte et fermée par Alertmanager, sans personne."""
    fautes = []
    if "EN SERVICE est le seul niveau où l'on arrête de pousser un module" not in charte:
        fautes.append("règle 11 : docs/CHARTE_STATUTS.md ne dit pas qu'EN SERVICE est le seul arrêt")
    alerte = [r for r in regles if r.get("alert") == "ModuleSousEnService"]
    if not alerte or "empire:module:niveau < 4.5" not in alerte[0]["expr"] or "group_left(session)" not in alerte[0]["expr"]:
        fautes.append("règle 11 : alerte ModuleSousEnService (niveau < 4.5 : sous PROBATION EN SERVICE, Ocyan 19/12 16:05 ET, avec sa session) absente")
    decides = {str(m["numero"]) for m in fiches if m["decision"] == "décidé" and "retire" not in m}
    sessions = {r["labels"]["numero"] for r in regles if r.get("record") == "empire:module:session"}
    if sessions != decides:
        fautes.append("règle 11 : %d modules décidés, %d sessions de poussée" % (len(decides), len(sessions)))
    try:
        am = rendre_alertmanager(racine)
    except Exception as e:  # gabarit illisible : faute, pas plantage
        return fautes + ["règle 11 : alertmanager.yml.j2 illisible (%s)" % e]
    routes = am.get("route", {}).get("routes") or []
    i = next((k for k, r in enumerate(routes) if r.get("matchers") == ['alertname="ModuleSousEnService"']), None)
    # Avant toute route générale (Hermes pour toute alerte, ntfy) et sans continue : ces quelque 200 alertes ne
    # partent que vers les issues.
    generale = next((k for k, r in enumerate(routes) if not any("ModuleSousEnService" in m or "SondeGatusRouge" in m
                                                               or "Watchdog\"" in m and "!=" not in m
                                                               for m in r.get("matchers", []))), len(routes))
    if i is None or i > generale or routes[i].get("receiver") != "issues-github" or routes[i].get("continue") \
            or routes[i].get("group_by") != ["numero"]:
        fautes.append("règle 11 : Alertmanager ne donne pas ModuleSousEnService, groupée par numéro, sans continue et "
                      "avant les routes générales, au récepteur issues-github")
    recepteurs = {r["name"]: r for r in am.get("receivers", [])}
    web = (recepteurs.get("issues-github") or {}).get("webhook_configs") or [{}]
    if "/v1/webhook?owner=" not in web[0].get("url", "") or not web[0].get("send_resolved"):
        fautes.append("règle 11 : récepteur issues-github sans webhook alertmanager-to-github ou sans send_resolved "
                      "(l'issue ne se fermerait pas à EN SERVICE)")
    return fautes

def t_fichiers_avant_validation(racine):
    """[R-20] classe « configuration validée par l'outil officiel qui lit un fichier posé plus tard dans la même boucle »
    (19/12 04:59Z : prometheus.yml validé par promtool check config avant que regles/niveaux.yml existe, passage en
    code 2). Pour chaque tâche template en boucle dont un élément est validé par « check config », chaque fichier de
    son rule_files posé par la même boucle doit l'être avant lui."""
    fautes = []
    for f in sorted(glob.glob(os.path.join(racine, "roles/*/tasks/*.yml"))):
        taches = yaml.safe_load(open(f, encoding="utf-8")) or []
        for t in taches if isinstance(taches, list) else []:
            if not isinstance(t, dict) or "ansible.builtin.template" not in t or not isinstance(t.get("loop"), list):
                continue
            items = [i for i in t["loop"] if isinstance(i, dict) and "dest" in i]
            dests = [i["dest"] for i in items]
            for k, i in enumerate(items):
                if "check config" not in str(i.get("validate", "")):
                    continue
                src = os.path.join(os.path.dirname(os.path.dirname(f)), "templates", i["src"])
                lus = re.findall(r"\}\}/([^\s\"*]+)\"", open(src, encoding="utf-8").read().split("rule_files:", 1)[-1]
                                 .split("\nalerting:", 1)[0]) if os.path.exists(src) else []
                for d in lus:
                    if d in dests and dests.index(d) > k:
                        fautes.append("%s : %s validé avant que %s soit posé (même boucle)"
                                      % (os.path.relpath(f, racine), i["dest"], d))
    return fautes



MEILLEUR_DEPUIS = 583  # [R-25] : fiches existantes au 19/12 07:04Z ; au-dessus, la comparaison du marché est exigée
PHRASE_R25 = "il faut s'assurer que ce soit le meilleur de sa catégorie"


def t_meilleur_du_marche(racine):
    """[R-25] [F-28] (Ocyan 19/12 07:04Z) : rien n'entre au registre sans être le meilleur de sa catégorie. Chaque
    fiche au-dessus de MEILLEUR_DEPUIS porte comparaison_marche (catégorie, au moins deux concurrents lus, raison).
    Partiel : que le module choisi soit vraiment le meilleur est jugé à la revue."""
    fautes = []
    rappels = lire(racine, "docs/RAPPELS.md").replace("\n   ", " ")
    if "[R-25]" not in rappels or PHRASE_R25 not in rappels:
        fautes.append("docs/RAPPELS.md n'a pas la règle [R-25] avec les mots d'Ocyan (« %s »)" % PHRASE_R25)
    fiches = json.loads(lire(racine, "docs/SLO_MODULES.json") or "{}").get("modules", [])
    for m in fiches:
        if int(m.get("numero", 0)) <= MEILLEUR_DEPUIS:
            continue
        c = m.get("comparaison_marche")
        nom = "fiche %s (%s)" % (m.get("numero"), str(m.get("module", ""))[:40])
        if not isinstance(c, dict):
            fautes.append("%s : « comparaison_marche » absente ([R-25])" % nom)
            continue
        if not str(c.get("categorie", "")).strip() or not str(c.get("raison", "")).strip():
            fautes.append("%s : catégorie ou raison du choix vide ([R-25])" % nom)
        concurrents = c.get("concurrents") or []
        complets = [x for x in concurrents if isinstance(x, dict)
                    and all(str(x.get(k, "")).strip() for k in ("module", "depot", "etoiles", "version"))]
        if len(complets) < 2:
            fautes.append("%s : moins de deux concurrents lus (module, depot, etoiles, version) ([R-25])" % nom)
    return fautes


RE_DECISION = re.compile(r"^- \[(D-\d{2})\] ")
RE_REGISTRE = re.compile(r"\(registre ((?:\d+(?:, )?)+)\)")
RE_ATTENTE = re.compile(r"en attente d'Ocyan|a posé une question")


RE_QUESTION = re.compile(r"^\d+\. ")
RE_LIMITE = re.compile(r"Limite : (paiement|effacement définitif|publication|envoi en son nom|ordinateur personnel|connexion)\b")


def _lignes_registre(l):
    return [int(n) for m in RE_REGISTRE.findall(l) for n in m.split(", ") if n]


def t_decision_deja_prise(racine):
    """[R-32] (Ocyan 21/12 15:23, heure de Toronto) : une question qu'il a déjà tranchée ne se repose pas. Chaque ligne du
    registre réglée par docs/DECISIONS.md n'est plus « en attente » nulle part ; docs/A_TRANCHER.md et la colonne « Décidé
    par » du registre listent les mêmes questions ; CLAUDE.md charge les décisions. Partiel : une question posée de vive
    voix par une session n'est pas dans le dépôt, donc pas vue ici."""
    fautes, reglees, ids = [], {}, set()
    if "@docs/DECISIONS.md" not in lire(racine, "CLAUDE.md"):
        fautes.append("CLAUDE.md ne charge plus @docs/DECISIONS.md : une session ne voit plus les décisions d'Ocyan")
    if "[R-32]" not in lire(racine, "docs/RAPPELS.md"):
        fautes.append("docs/RAPPELS.md n'a plus la règle [R-32]")
    for l in lire(racine, "docs/DECISIONS.md").splitlines():
        m = RE_DECISION.match(l)
        if not m:
            continue
        if m.group(1) in ids:
            fautes.append("docs/DECISIONS.md : identifiant %s repris" % m.group(1))
        ids.add(m.group(1))
        if not re.search(r"« [^»]+ »", l) and not re.search(r"\[[FR]-\d{2}\]|\[D-37\]|REGLES_PRODUCTION", l):
            fautes.append("docs/DECISIONS.md %s : ni ses mots entre « », ni la règle qui les porte" % m.group(1))
        for n in _lignes_registre(l):
            if n in reglees:
                fautes.append("docs/DECISIONS.md : registre %d réglé deux fois (%s et %s)" % (n, reglees[n], m.group(1)))
            reglees[n] = m.group(1)
    a_trancher = {n for l in lire(racine, "docs/A_TRANCHER.md").splitlines()
                  if RE_QUESTION.match(l) for n in _lignes_registre(l)}
    for l in lire(racine, "docs/A_TRANCHER.md").splitlines():
        if RE_QUESTION.match(l) and not RE_LIMITE.search(l):
            fautes.append("docs/A_TRANCHER.md : « %s » ne nomme aucune limite de [D-37] : la session décide elle-même" % l[:60])
    attente = {int(l.split("|")[1]) for l in lire(racine, "docs/REGISTRE_MODULES.md").splitlines()
               if re.match(r"\| *\d+ *\|", l) and RE_ATTENTE.search(l.strip().strip("|").split("|")[-1])}
    for ou, numeros in (("docs/A_TRANCHER.md", a_trancher), ("docs/REGISTRE_MODULES.md, « Décidé par »", attente)):
        for n in sorted(numeros & set(reglees)):
            fautes.append("%s : registre %d attend Ocyan, mais il l'a déjà tranché (docs/DECISIONS.md [%s])"
                          % (ou, n, reglees[n]))
    for n in sorted(attente - a_trancher - set(reglees)):
        fautes.append("registre %d est en attente d'Ocyan mais absent de docs/A_TRANCHER.md" % n)
    for n in sorted(a_trancher - attente - set(reglees)):
        fautes.append("docs/A_TRANCHER.md : registre %d n'est pas en attente dans « Décidé par »" % n)
    return fautes


TESTS = {
    "fichiers_avant_validation": t_fichiers_avant_validation,
    "charte_v2": t_charte_v2,
    "porte_llm_unique": t_porte_llm_unique,
    "workers_prefect_nomad": t_workers_prefect_nomad,
    "capa_classe": t_capa_classe,
    "molecule_couverture": t_molecule_couverture,
    "nomad_par_defaut": t_nomad_par_defaut,
    "hors_nomad_exception": t_hors_nomad_exception,
    "nomad_reglages": t_nomad_reglages,
    "nomad_serveurs_impair": t_nomad_serveurs_impair,
    "masque_unite_posee": t_masque_unite_posee,
    "dossier_systemd_cree": t_dossier_systemd_cree,
    "connexion_jamais_en_extra_vars": t_connexion_jamais_en_extra_vars,
    "bascule_attente": t_bascule_attente,
    "essai_hote_non_vise": t_essai_hote_non_vise,
    "nomad_journaux_disque": t_nomad_journaux_disque,
    "sli_sans_trafic": t_sli_sans_trafic,
    "ntfy_message_borne": t_ntfy_message_borne,
    "archive_racine_sans_initd": t_archive_racine_sans_initd,
    "portable_pause": t_portable_pause,
    "nomad_reserve": t_nomad_reserve,
    "preuve_chevauche": t_preuve_chevauche,
    "niveau_mesure_seulement": t_niveau_mesure_seulement,
    "cause_verifiee_seulement": t_cause_verifiee_seulement,
    "trou_au_plan": t_trou_au_plan,
    "rien_de_maison": t_rien_de_maison,
    "carte_fonctionnalites": t_carte_fonctionnalites,
    "fonctions_payantes": t_fonctions_payantes,
    "erreurs_connues": t_erreurs_connues,
    "objectif_du_jour": t_objectif_du_jour,
    "parallele_systeme": t_parallele_systeme,
    "source_unique": t_source_unique,
    "vps_epargne": t_vps_epargne,
    "plan_mise_en_service": t_plan_mise_en_service,
    "plafonds_eau": t_plafonds_eau,
    "socle_d_abord": t_socle_d_abord,
    "tour_sans_limite_vps": t_tour_sans_limite_vps,
    "fondateurs_d_abord": t_fondateurs_d_abord,
    "eau_nomad_prefect": t_eau_nomad_prefect,
    "mise_en_service_complete": t_mise_en_service_complete,
    "focus_par_lot": t_focus_par_lot,
    "hermes_charge_focus_rappels": t_hermes_charge_focus_rappels,
    "pieces_depot_listees": t_pieces_depot_listees,
    "retraits_suivis": t_retraits_suivis,
    "charte_vue_par_tous": t_charte_vue_par_tous,
    "preuve_travail": t_preuve_travail,
    "meilleur_du_marche": t_meilleur_du_marche,
    "decision_deja_prise": t_decision_deja_prise,
}


# ---------------------------------------------------------------- échantillons fautifs (fixtures négatives)

def remplacer(chemin, avant, apres):
    def f(r):
        p = os.path.join(r, chemin)
        t = open(p, encoding="utf-8").read()
        if avant not in t:
            raise SystemExit("fixture périmée : « %s » introuvable dans %s" % (avant[:60], chemin))
        open(p, "w", encoding="utf-8").write(t.replace(avant, apres, 1))
    return f


def ajouter_fichier(chemin, contenu):
    def f(r):
        os.makedirs(os.path.dirname(os.path.join(r, chemin)), exist_ok=True)
        open(os.path.join(r, chemin), "w", encoding="utf-8").write(contenu)
    return f


def ajouter_fin(chemin, texte):
    def f(r):
        open(os.path.join(r, chemin), "a", encoding="utf-8").write(texte)
    return f


# (test, ce que l'échantillon casse, modification)

def fiche_sans_comparaison(r):
    """Échantillon fautif de [R-25] : une fiche nouvelle sans comparaison du marché."""
    p = os.path.join(r, "docs/SLO_MODULES.json")
    d = json.load(open(p, encoding="utf-8"))
    d["modules"].append({"numero": MEILLEUR_DEPUIS + 1000, "module": "module neuf sans comparaison"})
    open(p, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=1))


def archive_racine_avec_initd(r):
    d = os.path.join(r, "roles", "essai_archive", "tasks")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "main.yml"), "w", encoding="utf-8").write(
        "- name: Archive\n  ansible.builtin.unarchive:\n    src: /var/tmp/x.tgz\n    dest: /\n    remote_src: true\n")


def complement_sans_dossier(r):
    d = os.path.join(r, "roles", "essai_complement", "tasks")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "main.yml"), "w", encoding="utf-8").write(
        "- name: Complément\n  ansible.builtin.copy:\n    dest: /etc/systemd/logind.conf.d/x.conf\n    content: x\n")


def unite_posee_masquee(r):
    d = os.path.join(r, "roles", "essai_masque", "tasks")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "main.yml"), "w", encoding="utf-8").write(
        "- name: Unité\n  ansible.builtin.template:\n    src: x.service.j2\n    dest: /etc/systemd/system/x.service\n"
        "- name: Masquée\n  ansible.builtin.systemd_service:\n    name: x.service\n    masked: true\n")


FIXTURES_PY = [
    ("decision_deja_prise", "choix technique demandé à Ocyan",
     remplacer("docs/A_TRANCHER.md", "\nAucune.", "\n1. **Vale ou un autre** : lequel ?")),
    ("decision_deja_prise", "question déjà tranchée remise à la liste d'attente",
     remplacer("docs/A_TRANCHER.md", "\nAucune.", "\n1. (registre 171) **claude-code-router** : oui ou non ? Limite : connexion.")),
    ("meilleur_du_marche", "fiche nouvelle sans comparaison du marché", fiche_sans_comparaison),
    ("meilleur_du_marche", "mots d'Ocyan de [R-25] retirés",
     remplacer("docs/RAPPELS.md", "il faut s'assurer que ce soit le meilleur\n   de sa catégorie", "on verra")),
    ("charte_v2", "preuve illisible devenue vraie par défaut",
     remplacer("roles/verite/templates/regles_niveaux.yml.j2", "or on() (0 * max(up{job=\"nomad\"} == 1))",
               "or on() vector(1)")),
    ("charte_v2", "preuve trouvée par ressemblance de nom",
     remplacer("docs/SLO_MODULES.json", 'gatus_results_endpoint_success{name=\\"prefect-worker-tour\\"}',
               'gatus_results_endpoint_success{name=~\\"prefect-worker.*\\"}')),
    ("charte_v2", "niveau RÉPOND sans son exemple",
     remplacer("docs/CHARTE_STATUTS.md", "   Exemple : Prometheus répond", "   Prometheus répond")),
    ("charte_v2", "règle 11 : issue jamais fermée à EN SERVICE",
     remplacer("roles/verite/templates/alertmanager.yml.j2",
               "/v1/webhook?owner={{ verite_issues_depot.split('/')[0] }}&repo={{ verite_issues_depot.split('/')[1] }}\"\n        send_resolved: true",
               "/v1/webhook?owner={{ verite_issues_depot.split('/')[0] }}&repo={{ verite_issues_depot.split('/')[1] }}\"\n        send_resolved: false")),
    ("charte_v2", "règle 11 : ModuleSousEnService part aussi sur ntfy et Hermes",
     remplacer("roles/verite/templates/alertmanager.yml.j2", "      receiver: issues-github\n      group_by: [numero]",
               "      receiver: issues-github\n      continue: true\n      group_by: [numero]")),
    ("charte_v2", "règle 11 : la route générale de Hermes passe avant ModuleSousEnService",
     remplacer("roles/verite/templates/alertmanager.yml.j2", "    - matchers: ['alertname=\"ModuleSousEnService\"']",
               "    - matchers: ['alertname!=\"Watchdog\"']\n      receiver: ntfy\n      continue: true\n"
               "    - matchers: ['alertname=\"ModuleSousEnService\"']")),
    ("porte_llm_unique", "décision 3 remise en question dans le plan",
     remplacer("docs/PLAN_MISE_EN_SERVICE.md", "La porte LLM unique : DÉCIDÉ, agentgateway devant, LiteLLM derrière",
               "La porte LLM unique : à trancher")),
    ("workers_prefect_nomad", "job des workers Prefect en service au lieu de system",
     remplacer("nomad/jobs/prefect-worker.nomad.hcl", 'type        = "system"', 'type        = "service"')),
    ("portable_pause", "portable rangé dans un groupe à part",
     remplacer("roles/portable_windows/templates/nomad.hcl.j2", 'node_pool  = "default"', 'node_pool  = "portable"')),
    ("nomad_par_defaut", "mots d'Ocyan du 18/12 21:42Z retirés de RAPPELS.md",
     remplacer("docs/RAPPELS.md", "EN SERVICE de base base base", "plus tard")),
    ("hors_nomad_exception", "nouveau service systemd posé hors Nomad sans exception",
     ajouter_fichier("roles/role_hors_nomad/templates/travail.service.j2", "[Service]\n")),
    ("archive_racine_sans_initd", "archive extraite à la racine sans exclure etc/init.d", archive_racine_avec_initd),
    ("masque_unite_posee", "rôle qui masque l'unité qu'il pose dans /etc/systemd/system", unite_posee_masquee),
    ("dossier_systemd_cree", "complément posé dans /etc/systemd/*.d sans créer le dossier", complement_sans_dossier),
    ("connexion_jamais_en_extra_vars", "commande écrite avec -e ansible_host",
     ajouter_fichier("docs/essai_extra_vars.md", "ansible-playbook site.yml --limit x -e ansible_host=192.168.0.9\n")),
    ("nomad_journaux_disque", "job Nomad aux journaux plus gros que son disque",
     remplacer("nomad/jobs/canari-nomad.nomad.hcl", "        max_files     = 1\n", "        max_files     = 20\n")),
    ("essai_hote_non_vise", "essai partiel sans tâche pour l'hôte jugé en échec",
     remplacer("roles/gitops_racine/templates/empire-gitops-racine.sh.j2",
               'if [ -n "${SAUTE[*]:-}" ] && aucun_play "$J/essai.log"; then', 'if false; then')),
    ("bascule_attente", "bascule netdata décidée après 2 min d'attente",
     remplacer("roles/netdata/tasks/main.yml", "  retries: 90\n  delay: 10\n", "  retries: 20\n  delay: 6\n")),
    ("sli_sans_trafic", "total d'événements sans « > 0 » (NaN sur 30 j)",
     remplacer("slo/alertmanager.yaml", "[{{.window}}])) > 0", "[{{.window}}]))")),
    ("ntfy_message_borne", "récepteur ntfy sans max_alerts",
     remplacer("roles/verite/templates/alertmanager.yml.j2", "        max_alerts: {{ verite_ntfy_max_alertes }}\n", "")),
    ("nomad_serveurs_impair", "quatre serveurs Nomad (nombre pair : même tolérance que 3)",
     remplacer("inventory/hosts.yml", "        empire-ia-portable2:\n        empire-ia-portable3:\n    nomad_clients:",
               "        empire-ia-portable2:\n    nomad_clients:")),
    ("nomad_reglages", "ordonnanceur binpack au lieu de spread",
     remplacer("roles/nomad/tasks/main.yml", "-scheduler-algorithm=spread", "-scheduler-algorithm=binpack")),
    ("preuve_chevauche", "mots d'Ocyan du 18/12 21:24Z retirés de FOCUS.md",
     remplacer("docs/FOCUS.md", "« OUI JE DIS OUI. »", "« oui. »")),
    ("niveau_mesure_seulement", "un chiffre cité sans dire qu'il se lit dans Prometheus",
     remplacer("docs/RAPPELS.md", "le chiffre se lit dans Prometheus (empire:module:niveau)", "le chiffre se lit ailleurs")),
    ("cause_verifiee_seulement", "hypothèse permise comme cause",
     remplacer("docs/RAPPELS.md", "Vérifier d'abord (skill", "Supposer (skill")),
    ("trou_au_plan", "tableau des trous retiré du plan",
     remplacer("docs/PLAN_MISE_EN_SERVICE.md", "| trouvé | trou | preuve |", "| trou |")),
    ("rien_de_maison", "remplaçant de la garde de sortie retiré de la section 6.5",
     remplacer("docs/PLAN_MISE_EN_SERVICE.md", "| garde de sortie de Hermes (`empire-garde-sortie`", "| garde de sortie de Hermes (")),
    ("fonctions_payantes", "Nomad retiré du tableau des fonctions payantes",
     remplacer("docs/REGISTRE_MODULES.md", "| HashiCorp Nomad | 42 |", "| Autre | 42 |")),
    ("carte_fonctionnalites", "carte sans sa version figée",
     remplacer("docs/fonctionnalites/prefect.md", "Version figée", "Version")),
    ("erreurs_connues", "nouveau rôle sans ses pannes connues",
     ajouter_fichier("roles/role_sans_pannes_connues/tasks/main.yml", "- name: rien\n  ansible.builtin.debug:\n")),
    ("objectif_du_jour", "objectif du jour retiré de FOCUS.md",
     remplacer("docs/FOCUS.md", "la charge du VPS répartie", "la charge ailleurs")),
    ("nomad_reserve", "client Nomad sans bloc reserved",
     remplacer("roles/nomad/templates/nomad.hcl.j2", "  reserved {", "  sans_reserve {")),
    ("nomad_reserve", "plafond recopié dans le rôle nomad",
     remplacer("roles/nomad/defaults/main.yml", "nomad_adresse_locale:", "nomad_plafond_tour: 85\nnomad_adresse_locale:")),
    ("vps_epargne", "job Nomad qui peut atterrir sur le VPS",
     remplacer("nomad/jobs/verite-sloth.nomad.hcl", 'value     = "leger"', 'value     = "rien"')),
    ("source_unique", "SLI de Sloth qui recalcule le CPU à côté",
     remplacer("slo/eau.yaml", 'max(machine:cpu_travail:pourcent{machine="vps"}) > bool 55',
               '(1 - avg(rate(node_cpu_seconds_total{machine="vps",mode="idle"}[2m]))) * 100 > bool 55')),
    ("source_unique", "eau.txt mesuré par un exportateur à côté",
     remplacer("roles/eau/templates/eau.json.j2", '"prometheus_api"', '"machines": {"vps": {"url": "http://100.64.0.1:9100/metrics"}}, "x"')),
    ("parallele_systeme", "fin du 1 par 1 retirée de FOCUS.md",
     remplacer("docs/FOCUS.md", "c'est fini le 1 par 1", "un module à la fois")),
    ("parallele_systeme", "contrainte de job Nomad sans sa raison",
     remplacer("nomad/jobs/autoscaler.nomad.hcl", "# contrainte : classe", "# classe")),
    ("plan_mise_en_service", "FOCUS.md ne cite plus le plan",
     remplacer("docs/FOCUS.md", "Le plan est docs/PLAN_MISE_EN_SERVICE.md", "Le plan est ailleurs")),
    ("plan_mise_en_service", "compteur maison D retiré du plan",
     remplacer("docs/PLAN_MISE_EN_SERVICE.md", "| D. lignes", "| lignes")),
    ("plafonds_eau", "plafond du VPS remis à 30 % (avant le 19/12 16:37Z)",
     remplacer("roles/eau/defaults/main.yml", "{vps: 55,", "{vps: 30,")),
    ("plafonds_eau", "consigne du 18/12 19:23Z (tour à 85) retirée de RAPPELS.md",
     remplacer("docs/RAPPELS.md", "La charge du CPU de la tour peut monter à 85", "La tour peut monter")),
    ("socle_d_abord", "mots d'Ocyan du 19/12 19:05Z retirés de FOCUS.md",
     remplacer("docs/FOCUS.md", "soient capables d'être installés", "soient là")),
    ("tour_sans_limite_vps", "plafond de 20 % du VPS recopié sur la tour",
     remplacer("host_vars/tour.yml", 'gitops_racine_cpu_max: ""', 'gitops_racine_cpu_max: "20%"')),
    ("fondateurs_d_abord", "Backstage passé avant Sloth",
     remplacer("docs/FOCUS.md", "  2. Sloth :", "  2. Backstage :")),
    ("mise_en_service_complete", "consigne du 18/12 18:54Z retirée de FOCUS.md",
     remplacer("docs/FOCUS.md", "« reprend la mise en service complète", "« reprend la")),
    ("eau_nomad_prefect", "worker Prefect cloué à une machine dans un job Nomad",
     ajouter_fichier("nomad/jobs/prefect-worker.nomad.hcl", 'job "w" {\n  node_pool = "portable"\n group "g" { task "t" {'
                     ' driver = "raw_exec"\n  config { command = "prefect" args = ["worker", "start"] } } } }\n')),
    ("focus_par_lot", "nouvelle entrée de lot sans point du FOCUS",
     ajouter_fichier("changements.d/lot-qui-ne-dit-rien.md", "## 18/12 : lot qui ne dit rien\n- Un changement.\n")),
    ("hermes_charge_focus_rappels", "rappels plus chargés après le focus",
     remplacer("roles/hermes_config/defaults/main.yml", '"{{ hermes_focus_seul }}\\n\\n{{ hermes_rappels_texte }}"',
               '"{{ hermes_focus_seul }}"')),
    ("hermes_charge_focus_rappels", "source des rappels déplacée",
     remplacer("roles/hermes_config/defaults/main.yml", "hermes_rappels_source: docs/RAPPELS.md", "hermes_rappels_source: docs/AUTRE.md")),
    ("pieces_depot_listees", "nouveau script maison non inscrit",
     ajouter_fichier("roles/production_flux/files/nouvelle_piece_maison.py", "print('maison')\n")),
    ("retraits_suivis", "fichier d'unité retiré sans suivi",
     remplacer("inventory/hosts.yml", "modules_retires_fichiers_utilisateur: [evolution-traits.timer,",
               "modules_retires_fichiers_utilisateur: [piece-oubliee.service, evolution-traits.timer,")),
    ("charte_vue_par_tous", "CLAUDE.md ne charge plus les rappels",
     remplacer("CLAUDE.md", "@docs/RAPPELS.md\n", "")),
    ("preuve_travail", "phrase « une preuve vérifie le travail » retirée de la charte",
     remplacer("docs/CHARTE_STATUTS.md", PHRASE_PREUVE_TRAVAIL, "Une preuve suffit")),
    ("preuve_travail", "nouvelle fiche dont la preuve ne vérifie que la réponse",
     remplacer("docs/SLO_MODULES.json", '"sli_requete": "prefect_flow_runs_terminal_total : flux hors CRASHED sur tous les '
               'flux terminés (prometheus-prefect-exporter)"', '"sli_requete": "HTTP 200 sur /api/health du serveur Prefect"')),
    ("preuve_travail", "objectif « mesure des machines » de Prometheus retiré",
     remplacer("slo/prometheus.yaml", "count(machine:plafond_cpu:pourcent unless", "count(machine:autre:pourcent unless")),
    ("preuve_travail", "sonde slo-<service> qui ne lit que le premier objectif",
     remplacer("roles/verite/templates/57-verite.yaml.j2", "query={{ ('min(1 - (slo:sli_error", "query={{ ('(1 - (slo:sli_error")),
]

# (nom, politique, fichier d'entrée, modification, message attendu dans la sortie de Conftest)
FIXTURES_CONFTEST = [
    ("vieux_plafond_vps", "policy/docs", None,
     ajouter_fin("docs/PLAN_PRODUCTION.md", "\nPreuve : le VPS reste sous 30 % de CPU.\n"), "ancien plafond du VPS"),
    ("regle_sans_id", "policy/regles", None, ajouter_fin("docs/FOCUS.md", "\n- Nouvelle règle écrite sans identifiant.\n"),
     "règle sans identifiant"),
    ("id_sans_test", "policy/regles", None, ajouter_fin("docs/RAPPELS.md", "\n4. [R-99] **Nouveau rappel sans test.**\n"),
     "R-99 : règle sans test"),
    ("id_repris_loin", "policy/regles", None, ajouter_fin("docs/FOCUS.md", "\n- [F-01] Une autre règle cachée sous un identifiant testé.\n"),
     "identifiant repris"),
    ("sonde_inventee", "policy/regles", None, remplacer(TABLEAU, "`sonde:squelette`", "`sonde:sonde-qui-n-existe-pas`"),
     "introuvable"),
    ("test_statique_invente", "policy/regles", None, remplacer(TABLEAU, "`focus_par_lot`", "`test_qui_n_existe_pas`"),
     "introuvable"),
    ("essai_pas_joue", "policy/regles", None,
     remplacer(TABLEAU, "`essai:roles/production_flux/files/squelette.py`", "`essai:roles/eau/files/eau_mesure.py`"),
     "essai --tester pas joué"),
    ("motif_absent", "policy/regles", None,
     remplacer(TABLEAU, "regles_niveaux.yml.j2:empire:modules:par_niveau`", "regles_niveaux.yml.j2:texte que personne n'a écrit`"),
     "fichier absent ou sans"),
    ("mal_classe", "policy/regles", None,
     remplacer(TABLEAU, "| `sonde:zero-maison` | exécution |", "| `sonde:zero-maison` | statique |"),
     "mal classé"),
    ("ligne_orpheline", "policy/regles", None,
     remplacer(TABLEAU, "\n| F-00 |", "\n| F-98 | `focus_par_lot` | statique | règle disparue |\n| F-00 |"),
     "F-98 : ligne du tableau"),
    ("hermes_sur_la_tour", "policy/hermes_vps", "site.yml",
     remplacer("site.yml", "- name: VPS (srv1928513)\n  hosts: vps", "- name: VPS (srv1928513)\n  hosts: tour"), "[F-01]"),
    ("statut_ecrit_main", "policy/registre", "docs/SLO_MODULES.json",
     remplacer("docs/SLO_MODULES.json", '"numero":', '"statut": "EN SERVICE", "numero":'), "écrit à la main"),
    ("alerte_slo_eteinte", "policy/slo", "slo/eau.yaml",
     remplacer("slo/eau.yaml", "    page_alert:", "    page_alerte_retiree:"), "« page_alert » de Sloth absente"),
    ("apt_sans_cache", "policy/eau", "roles/atop/tasks/main.yml",
     remplacer("roles/atop/tasks/main.yml", "    cache_valid_time: 3600", "    # cache retiré"), "sans cache_valid_time"),
]


def copie(racine):
    d = tempfile.mkdtemp(prefix="regles_")
    shutil.copytree(racine, os.path.join(d, "r"), ignore=shutil.ignore_patterns(".git", "__pycache__", ".ansible"))
    return os.path.join(d, "r")


def fixtures(racine, sortie):
    os.makedirs(sortie, exist_ok=True)
    rate = 0
    for nom, quoi, modif in FIXTURES_PY:
        r = copie(racine)
        modif(r)
        fautes = TESTS[nom](r)
        if fautes:
            print("ATTRAPÉ  %-28s %s -> %s" % (nom, quoi, fautes[0]))
        else:
            print("RATÉ     %-28s %s : le test n'a rien vu" % (nom, quoi))
            rate += 1
        shutil.rmtree(os.path.dirname(r))
    for nom, politique, fichier, modif, attendu in FIXTURES_CONFTEST:
        r = copie(racine)
        modif(r)
        cible = os.path.join(sortie, nom + (os.path.splitext(fichier)[1] if fichier else ".json"))
        if fichier:
            shutil.copy(os.path.join(r, fichier), cible)
        else:
            with open(cible, "w", encoding="utf-8") as f:
                json.dump(extraire(r), f, ensure_ascii=False, indent=1)
        with open(os.path.join(sortie, nom + ".attendu"), "w", encoding="utf-8") as f:
            f.write("%s\n%s\n" % (politique, attendu))
        shutil.rmtree(os.path.dirname(r))
    if rate:
        print("%d échantillon(s) fautif(s) non attrapé(s) : un test ne teste rien" % rate)
    return 1 if rate else 0


def dependances(fn, vus=None):
    """[R-28] (Ocyan 20/12 18:39Z) : chemins du dépôt qu'un test lit, tirés de son code et des fonctions qu'il appelle
    (chaînes avec « / », noms de la racine, %s et {} lus comme *). Vide = le test joue toujours."""
    import types
    vus = set() if vus is None else vus
    vus.add(fn)
    chaines, noms = set(), set()

    def parcourir(c):
        for k in c.co_consts:
            if isinstance(k, str):
                chaines.add(k)
            elif isinstance(k, types.CodeType):
                parcourir(k)
            elif isinstance(k, (tuple, frozenset)):
                chaines.update(x for x in k if isinstance(x, str))
        noms.update(c.co_names)

    parcourir(fn.__code__)
    for n in noms:
        g = globals().get(n)
        if isinstance(g, types.FunctionType) and g not in vus:
            chaines |= dependances(g, vus)
        elif isinstance(g, str):
            chaines.add(g)
        elif isinstance(g, (list, tuple)):
            for x in g:
                chaines.update(y for y in (x if isinstance(x, (list, tuple)) else [x]) if isinstance(y, str))
    return chaines


def _touche_test(fn, touches, racine):
    import fnmatch
    hauts = set(os.listdir(racine))
    motifs = set()
    for c in dependances(fn):
        if not c or len(c) > 200 or any(x in c for x in " \n\t") or c.startswith(("http", "/")):
            continue
        if "/" in c or c in hauts:
            motifs.add(re.sub(r"%[sd]|\{[^}]*\}", "*", c))
    if not motifs:
        return True
    for f in touches:
        for m in motifs:
            if any(x in m for x in "*?["):
                pre = m.split("*")[0].split("?")[0].split("[")[0]
                if fnmatch.fnmatchcase(f, m) or ("/" in pre and f.startswith(pre)):
                    return True
            elif f == m or f.startswith(m.rstrip("/") + "/"):
                return True
    return False


def touches_ci():
    """Fichiers changés (TOUCHES, posé par la barrière 1), ou None = tout : COMPLET (fin de chapitre)."""
    t = os.environ.get("TOUCHES")
    if not t:
        return None
    with open(t, encoding="utf-8") as h:
        liste = [l.strip() for l in h if l.strip()]
    if os.environ.get("COMPLET") == "true":
        return None
    return liste


def verifier(racine):
    fautes = 0
    touches = touches_ci()
    for nom, test in TESTS.items():
        if touches is not None and not _touche_test(test, touches, racine):
            print("%-28s sauté (aucun de ses fichiers n'a changé)" % nom)
            continue
        f = test(racine)
        print("%-28s %s" % (nom, "OK" if not f else "ROUGE"))
        for x in f:
            print("::error title=règle %s::%s" % (nom, x))
        fautes += len(f)
    sans = [l for l in tableau(racine) if l["test"] == "sans test"]
    for l in sans:
        print("::warning title=règle sans test %s::%s" % (l["id"], l["quoi"]))
    ids = {l["id"] for l in tableau(racine)}
    print("%d identifiants, %d sans test (avertissement ci-dessus)" % (len(ids), len({l["id"] for l in sans})))
    return 1 if fautes else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["extraire", "verifier", "fixtures"])
    ap.add_argument("--racine", default=RACINE)
    ap.add_argument("--sortie")
    a = ap.parse_args()
    if a.action == "extraire":
        with open(a.sortie, "w", encoding="utf-8") as f:
            json.dump(extraire(a.racine), f, ensure_ascii=False, indent=1)
        return 0
    if a.action == "fixtures":
        return fixtures(a.racine, a.sortie)
    return verifier(a.racine)


if __name__ == "__main__":
    sys.exit(main())
