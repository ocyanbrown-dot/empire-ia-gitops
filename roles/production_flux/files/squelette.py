#!/usr/bin/env python3
"""Preuve du squelette (Ocyan 13:20 et 14:52 : « je veux plus d'appels, c'est du code maintenant »).

Colle, rien d'inventé : ce script ne fait que compter, dans les journaux des modules officiels déjà en place.
  1. Hermes (NousResearch/hermes-agent) : ~/.hermes/state.db, sessions par jour (une session = au moins un appel de modèle),
     et ~/.hermes/cron/jobs.json, où chaque tâche est soit du CODE (no_agent, option officielle d'Hermes), soit une GARDE
     (monitor_script : le modèle ne part que si le script voit un changement), soit un MODÈLE À CHAQUE PASSAGE (même consigne
     relancée : appel répété par définition, à transformer en code).
  2. La porte LLM (porte/logs/porte.jsonl) : appels par jour.
  3. Langfuse v4 (tour, API Observations v2) : générations par jour, et appels répétés (appels_repetes.py, même dossier).
  4. Prefect (serveur de la tour) : exécutions des tâches « muscle-* » servies par le cache INPUTS (état Cached) sur 7 jours,
     c'est-à-dire des appels de modèle remplacés par un résultat déjà calculé.

  squelette.py            -> ~/empire-ia/etat/squelette.txt et .json, sonde Gatus squelette
  squelette.py --tester   essais sans réseau ; imprime SQUELETTE_OK
"""
import datetime
import json
import os
import re
import sqlite3
import subprocess
import sys
import urllib.request
from collections import Counter

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import appels_repetes  # noqa: E402  (même dossier, déployé par le même rôle)

HOME = os.path.expanduser("~")
E = os.path.join(HOME, "empire-ia")
H = os.path.join(HOME, ".hermes")
SORTIE = os.path.join(E, "etat/squelette")
API = os.environ.get("PREFECT_API_URL", "http://127.0.0.1:4200/api")
JOURS = 7
def jours_recents(maintenant):
    return [(maintenant.date() - datetime.timedelta(days=i)).isoformat() for i in range(JOURS - 1, -1, -1)]


def classer_cron(j):
    if j.get("no_agent"):
        return "code"
    if j.get("monitor_script") or j.get("monitor_url") or j.get("script"):
        return "garde"
    return "modele"


def passages_par_jour(j, maintenant):
    """Passages réels par jour depuis la création (repeat.completed), sinon déduits de l'intervalle."""
    fait = (j.get("repeat") or {}).get("completed")
    try:
        cree = datetime.datetime.fromisoformat(j.get("created_at"))
        age = max((maintenant - cree.replace(tzinfo=None)).total_seconds() / 86400, 1 / 24)
    except (TypeError, ValueError):
        age = None
    if isinstance(fait, int) and age:
        return fait / age
    m = (j.get("schedule") or {}).get("minutes")
    return 1440.0 / m if m else 0.0


def crons(maintenant):
    try:
        jobs = json.load(open(os.path.join(H, "cron/jobs.json"), encoding="utf-8")).get("jobs", [])
    except (OSError, ValueError) as e:
        return [], "jobs.json d'Hermes illisible (%s)" % type(e).__name__
    out = []
    for j in jobs:
        if not j.get("enabled", True) or j.get("state") == "paused":
            continue
        out.append({"id": j.get("id"), "nom": j.get("name") or j.get("id"), "genre": classer_cron(j),
                    "par_jour": round(passages_par_jour(j, maintenant), 1)})
    return out, None


def sessions_hermes(depuis=""):
    """-> (Counter jour -> sessions, Counter jour -> sessions de cron, Counter id de tâche -> sessions depuis), cause."""
    tout, cron, job = Counter(), Counter(), Counter()
    try:
        c = sqlite3.connect("file:%s?mode=ro" % os.path.join(H, "state.db"), uri=True, timeout=10)
        cols = [r[1] for r in c.execute("PRAGMA table_info(sessions)")]
        deb = next((x for x in ("started_at", "created_at", "start_time") if x in cols), None)
        if not deb:
            return tout, cron, job, "state.db : colonnes inattendues (%s)" % ", ".join(cols)
        # Hermes Agent nomme une session de cron de deux façons : l'ancien id « cron_<tâche>_<AAAAMMJJ_HHMMSS> », et
        # depuis le runtime unifié un id « local-* » avec source = 'cron', relié à sa tâche par son admission
        # (session_admissions, principal « cron-owner », request_id « cron:<tâche>:<exécution> »). Lire seulement
        # l'ancien id comptait 0 session de cron chaque jour (persistence/sqlite/_state/keys.py de Hermes Agent).
        src = ", source" if "source" in cols else ", NULL"
        adm = {}
        try:
            for cible, req in c.execute("SELECT target_session_id, request_id FROM session_admissions "
                                        "WHERE principal_id = 'cron-owner' ORDER BY seq"):
                m = re.match(r"cron:([^:]+):", str(req or ""))
                if m and cible not in adm:
                    adm[cible] = m.group(1)
        except sqlite3.Error:
            pass
        for sid, d, source in c.execute("SELECT id, %s%s FROM sessions" % (deb, src)):
            try:
                t = datetime.datetime.fromtimestamp(float(d)) if isinstance(d, (int, float)) else \
                    datetime.datetime.fromisoformat(str(d)[:19])
            except (TypeError, ValueError):
                continue
            k = t.date().isoformat()
            tout[k] += 1
            m = re.match(r"cron_(.+)_\d{8}_\d{6}$", str(sid)) or re.match(r"cron_([0-9a-f]+)", str(sid))
            tache = m.group(1) if m else adm.get(sid)
            if tache or source == "cron":
                cron[k] += 1
                if k >= depuis and tache:
                    job[tache] += 1
    except sqlite3.Error as e:
        return tout, cron, job, "state.db illisible (%s)" % type(e).__name__
    return tout, cron, job, None


def porte_par_jour(lignes):
    n = Counter()
    for d in lignes:
        ts = str(d.get("ts") or d.get("t") or d.get("date") or "")
        if len(ts) >= 10 and d.get("inference", True):
            n[ts[:10]] += 1
    return n


def generations_par_jour(observations):
    """Générations Langfuse par jour local (startTime de l'API Observations v2, en UTC)."""
    n = Counter()
    for o in observations:
        t = str(o.get("startTime") or o.get("start_time") or "")
        try:
            d = datetime.datetime.fromisoformat(t.replace("Z", "+00:00"))
        except ValueError:
            continue
        n[(d.astimezone() if d.tzinfo else d).date().isoformat()] += 1
    return n


def noms_langfuse(observations):
    """Générations Langfuse par nom : dit qui remplit Langfuse (plugin de Hermes, proxy LiteLLM, autres)."""
    return Counter(str(o.get("name") or "(sans nom)") for o in observations)


def porte_appelants(lignes, jour):
    """Appels d'inférence de la porte du jour donné, par appelant (pour savoir d'où vient le compte du jour)."""
    n = Counter()
    for d in lignes:
        ts = str(d.get("ts") or d.get("t") or d.get("date") or "")
        if ts[:10] == jour and d.get("inference", True):
            n[d.get("appelant") or d.get("caller") or "inconnu"] += 1
    return n


def prefect_caches(depuis):
    """Exécutions muscle-* servies par le cache INPUTS (API officielle de Prefect, /task_runs/count)."""
    corps = {"task_runs": {"name": {"like_": "muscle-"},
                           "state": {"name": {"any_": ["Cached"]}},
                           "start_time": {"after_": depuis}}}
    total = {"task_runs": {"name": {"like_": "muscle-"}, "start_time": {"after_": depuis}}}
    out = []
    try:
        for b in (corps, total):
            q = urllib.request.Request(API + "/task_runs/count", data=json.dumps(b).encode(),
                                       headers={"Content-Type": "application/json"})
            out.append(int(json.load(urllib.request.urlopen(q, timeout=20))))
    except (OSError, ValueError) as e:
        return None, None, "Prefect injoignable (%s)" % type(e).__name__
    return out[0], out[1], None


def rapport():
    m = datetime.datetime.now()
    jours = jours_recents(m)
    cr, c1 = crons(m)
    s_tout, s_cron, s_job, c2 = sessions_hermes(jours[0])
    lignes, c3 = appels_repetes.lire_porte()
    po = porte_par_jour(lignes)
    t0 = m.timestamp()
    obs, c4 = appels_repetes.generations(appels_repetes.iso(t0 - JOURS * 86400), appels_repetes.iso(t0),
                                         "core,basic,io,model", garder=appels_repetes.alleger)
    lf = generations_par_jour(obs)
    caches, muscles, c5 = prefect_caches((m - datetime.timedelta(days=JOURS)).isoformat())
    rep_lf = appels_repetes.grouper(obs)
    rep_po = appels_repetes.porte(lignes, t0)
    qui = porte_appelants(lignes, jours[-1])
    noms = noms_langfuse(obs)
    causes = [c for c in (c1, c2, c3, c4, c5) if c]

    for c in cr:
        c["appels_7j"] = s_job[c["id"]] if c["genre"] != "code" else 0
    code = [c for c in cr if c["genre"] == "code"]
    reste = sorted([c for c in cr if c["genre"] != "code" and c["appels_7j"] > 0], key=lambda c: -c["appels_7j"])
    repetes_jour = round(sum(c["appels_7j"] for c in reste) / JOURS, 1)
    t = ["SQUELETTE : appels de modèle et part transformée en code (écrit %s, rôle production_flux de GitOps)"
         % m.strftime("%d/%m %H:%M"),
         "", "Appels de modèle par jour (7 derniers jours) :",
         "  jour        Hermes (dont cron)   porte   Langfuse"]
    for j in jours:
        t.append("  %s  %6d (%4d)        %6d   %6d" % (j, s_tout[j], s_cron[j], po[j], lf[j]))
    t.append("  Langfuse sur 7 jours par nom : %s" % (", ".join("%s %d" % kv for kv in noms.most_common(8)) or "aucun"))
    t.append("  porte du %s par appelant : %s" % (jours[-1], ", ".join("%s %d" % kv for kv in qui.most_common()) or "aucun"))
    t += ["",
          "Tâches planifiées d'Hermes (%d actives), appels de modèle réels sur 7 jours (sessions cron de state.db) :" % len(cr)]
    for c in sorted(cr, key=lambda c: -c["appels_7j"]):
        t.append("  %-28s %-7s %4d appels  (%s passages par jour)" % (c["nom"], c["genre"], c["appels_7j"], c["par_jour"]))
    t += ["  code = no_agent (aucun modèle) ; garde = un script décide si le modèle part ; modele = modèle à chaque passage",
          "  appels répétés venant des tâches planifiées : environ %s par jour" % repetes_jour]
    t += ["",
          "Cache Prefect INPUTS sur 7 jours : %s exécutions « muscle » servies sans modèle, sur %s"
          % ("?" if caches is None else caches, "?" if muscles is None else muscles),
          "Appels identiques vus 2 fois ou plus sur 7 jours : Langfuse %d groupes, porte %d groupes"
          % (len(rep_lf), len(rep_po)),
          "",
          "TRANSFORMÉS EN CODE : %d tâches Hermes en code + %s appels servis par le cache"
          % (len(code), "?" if caches is None else caches),
          "RESTE À TRANSFORMER : %d tâches Hermes qui ont appelé le modèle sur 7 jours + %d groupes d'appels répétés"
          % (len(reste), len(rep_lf) + len(rep_po))]
    if rep_lf:
        t += ["", "Les plus gros groupes de Langfuse (même nom, même modèle, même entrée) :"]
        t += ["  Langfuse %5d fois  %s (%s) : %s" % (c["n"], c["nom"], c["modele"] or "?",
                                                   c["extrait"][:90].replace("\n", " ")) for c in rep_lf[:8]]
    if rep_po:
        t += ["", "Les plus gros groupes de la porte (même corps envoyé plusieurs fois, appels d'inférence seulement) :"]
        t += ["  " + appels_repetes.ligne_groupe(c) for c in rep_po[:8]]
    for c in causes:
        t.append("NON LU : " + c)
    res = {"date": m.isoformat(timespec="seconds"), "jours": {j: {"hermes": s_tout[j], "hermes_cron": s_cron[j],
           "porte": po[j], "langfuse": lf[j]} for j in jours}, "porte_appelants_jour": dict(qui), "crons": cr, "cache_prefect": caches,
           "muscles": muscles, "repetes_langfuse": len(rep_lf), "repetes_porte": len(rep_po), "groupes_porte": rep_po[:20],
           "causes": causes}
    os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
    json.dump(res, open(SORTIE + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(SORTIE + ".txt", "w", encoding="utf-8").write("\n".join(t) + "\n")
    print("\n".join(t))
    ok = not causes and not reste and not rep_lf and not rep_po
    if os.path.exists(appels_repetes.POINTEUR):
        subprocess.run([appels_repetes.POINTEUR, "squelette", "true" if ok else "false"], capture_output=True, timeout=20)
    return 0


def tester():
    ko = []
    m = datetime.datetime(2026, 12, 17, 12, 0)
    if classer_cron({"no_agent": True, "script": "a.sh"}) != "code" or classer_cron({"script": "gate.sh"}) != "garde" \
            or classer_cron({"prompt": "fais X"}) != "modele":
        ko.append("classer")
    j = {"repeat": {"completed": 20}, "created_at": "2026-12-07T12:00:00-05:00"}
    if passages_par_jour(j, m) != 2.0:
        ko.append("passages:%s" % passages_par_jour(j, m))
    if passages_par_jour({"schedule": {"minutes": 30}}, m) != 48.0:
        ko.append("intervalle")
    p = porte_par_jour([{"ts": "2026-12-17T01:00:00"}, {"ts": "2026-12-17T02:00:00"}, {"ts": "2026-12-16T02:00:00"},
                        {"ts": "2026-12-16T03:00:00", "inference": False}])
    if p["2026-12-17"] != 2 or p["2026-12-16"] != 1:
        ko.append("porte:%s" % dict(p))
    if generations_par_jour([{"startTime": "2026-12-17T12:00:00Z"}]).get("2026-12-17") != 1:
        ko.append("langfuse_jour")
    if porte_appelants([{"ts": "2026-12-17T01:00:00", "appelant": "a"}, {"ts": "2026-12-17T02:00:00"}], "2026-12-17") \
            != {"a": 1, "inconnu": 1}:
        ko.append("appelants")
    if len(jours_recents(m)) != 7 or jours_recents(m)[-1] != "2026-12-17":
        ko.append("jours")
    print("SQUELETTE_OK" if not ko else "SQUELETTE_KO " + " ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    sys.exit(rapport())
