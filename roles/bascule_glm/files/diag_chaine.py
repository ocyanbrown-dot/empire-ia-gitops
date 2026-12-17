#!/usr/bin/env python3
"""Géré par Ansible (empire-ia-gitops, rôle bascule_glm). Lecture seule : ne change rien.
Relevé de la chaîne des Reels avant 07:00 (ordre du 17/12) : tour joignable sous le nom « tour », base ootto lisible,
étape de rendu du workflow, sondes de production rouges et qui les pointe. Écrit etat/diag_chaine_7h.txt."""
import datetime, glob, json, os, re, sqlite3, subprocess, sys, urllib.request

E = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.expanduser("~")
OTTOO = os.path.join(H, ".hermes/scripts/ottoo/state/ottoo.db")
ROUGES = ("l49-proactivite", "publication-recente", "taches-lancees-jour", "heartbeat-ame", "transaction-glm", "repli-quota-glm", "garde-glm")
L = []


def sh(cmd, t=20):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=t)
        return r.returncode, (r.stdout + r.stderr).strip()[-400:]
    except Exception as x:
        return None, "%s : %s" % (type(x).__name__, x)


L.append("Relevé de la chaîne des Reels, %s, utilisateur %s" % (datetime.datetime.now().astimezone().strftime("%d/%m %H:%M %Z"), os.environ.get("USER", "?")))
# 1. tour
c, o = sh(["getent", "hosts", "tour"])
L.append("tour, résolution système (getent) : %s" % (o or "aucune (le nom n'existe que comme alias SSH)"))
c, o = sh(["ssh", "-G", "tour"])
hn = re.search(r"^hostname (.+)$", o, re.M)
L.append("tour, alias SSH de %s : HostName %s" % (H, hn.group(1) if hn else "?"))
c, o = sh(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "tour", "hostname; test -d /mnt/hdd/media-out && echo media-out-ok"], 25)
L.append("tour, ssh godadmin : code %s, %s" % (c, o.replace("\n", " ")))
c, o = sh(["ssh", "-F", "/dev/null", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "tour", "true"], 15)
L.append("tour, ssh SANS le fichier d'alias (comme un service lancé sans HOME) : code %s, %s" % (c, o.replace("\n", " ")[:160]))
# 2. ootto
for mode in ("ro", "rw"):
    try:
        con = sqlite3.connect("file:%s?mode=%s" % (OTTOO, mode), uri=True, timeout=5)
        tables = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]
        n = ""
        if "storyboards" in tables:
            cols = [r[1] for r in con.execute("pragma table_info(storyboards)")]
            st = next((x for x in ("statut", "status", "approbation") if x in cols), None)
            if st:
                n = ", storyboards par %s : %s" % (st, dict(con.execute("select %s, count(*) from storyboards group by 1" % st).fetchall()))
        jm = con.execute("pragma journal_mode").fetchone()[0]
        L.append("ottoo.db mode %s : OUVERTE, %d tables, journal %s%s" % (mode, len(tables), jm, n))
        con.close()
    except Exception as x:
        L.append("ottoo.db mode %s : ÉCHEC %s : %s" % (mode, type(x).__name__, x))
st = os.stat(os.path.dirname(OTTOO))
L.append("dossier de la base : droits %o, propriétaire uid %d (moi %d) ; fichiers -wal/-shm : %s" % (
    st.st_mode & 0o777, st.st_uid, os.getuid(), [os.path.basename(p) for p in glob.glob(OTTOO + "-*")] or "aucun"))
# 3. workflow
for compte in ("alwaysgraceblair", "nicoleandjacques"):
    p = os.path.join(E, "etat/workflow", compte, "dernier.json")
    try:
        d = json.load(open(p))
        ko = [(k, v.get("preuve", "")[:160]) for k, v in d.get("etapes", {}).items() if not v.get("ok")]
        L.append("workflow %s cycle %s : %s" % (compte, d.get("cycle"), "; ".join("%s %s" % x for x in ko[:2]) or "tout vert"))
    except Exception as x:
        L.append("workflow %s : pas de dernier cycle (%s)" % (compte, type(x).__name__))
# 4. sondes rouges : état Gatus et qui les pointe
# quota Ghost lu par garde_ghost.py : un rouge GLM dû au quota vide n'est pas une panne (ADR 0010)
try:
    q = json.load(open(os.path.join(E, "etat/ghost_quota.json")))
    L.append("quota Ghost (garde_ghost.py, %s) : %s" % (q.get("maj"), q.get("message") or "pas de refus ni de semaine vide lus"))
except Exception as x:
    L.append("quota Ghost : etat/ghost_quota.json illisible (%s)" % type(x).__name__)
try:
    s = json.load(urllib.request.urlopen("http://127.0.0.1:8090/api/v1/endpoints/statuses?page=1&pageSize=1000", timeout=10))
    for e in s:
        if e.get("name") in ROUGES:
            res = e.get("results") or []
            dern = res[-1] if res else {}
            vert = next((r.get("timestamp") for r in reversed(res) if r.get("success")), None)
            L.append("Gatus %s : %s, dernier vert vu %s, erreur %s" % (e["key"], "VERT" if dern.get("success") else "ROUGE", vert or "aucun dans l'historique gardé",
                                                                       (dern.get("errors") or ["-"])[0][:120]))
except Exception as x:
    L.append("Gatus illisible : %s" % x)
racines = [os.path.join(E, d) for d in ("scripts", "bibliotheque", "vole", "preuves", "services/gatus/conf.d")] + [os.path.join(H, ".hermes/scripts"), os.path.join(H, ".config/systemd/user")]
for nom in ROUGES[:4]:
    c, o = sh(["grep", "-rIl", "--exclude=*.bak*", "--exclude=*.avant*", "--exclude-dir=__pycache__", nom] + [r for r in racines if os.path.isdir(r)], 30)
    L.append("qui pointe %s : %s" % (nom, " | ".join(o.splitlines()[:8]) or "personne"))
c, o = sh(["crontab", "-l"])
L.append("crontab : %d lignes actives" % len([l for l in o.splitlines() if l.strip() and not l.startswith("#")]))
c, o = sh(["systemctl", "--user", "list-timers", "--all", "--no-pager", "--plain"])
L.append("minuteries utilisateur (prod, reels, ootto, workflow, publi) :")
L += ["  " + l[:200] for l in o.splitlines() if re.search(r"prod|reel|ootto|workflow|publi|tache|proactiv|ame", l, re.I)][:25]
out = os.path.join(E, "etat/diag_chaine_7h.txt")
open(out, "w").write("\n".join(L) + "\n")
print("\n".join(L))
