#!/usr/bin/env python3
"""Géré par Ansible (empire-ia-gitops, rôle bascule_glm). Relevé : qui a mangé l'allocation GLM de la semaine Ghost.
Sources (lecture seule) : porte/logs/porte.jsonl (chaque appel à Ghost, jetons, empreinte du corps), ~/.hermes/state.db
(sessions de Hermes : source, tâche cron, modèle, jetons), ~/.hermes/cron/jobs.json (nom des tâches cron).
Usage : glm_consommation.py [--depuis ISO] [--pose ISO] [--sortie fichier]"""
import collections, datetime, json, os, re, sqlite3, sys

E = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.expanduser("~/.hermes")
FLASH = (0.2, 0.8)


def arg(nom, defaut):
    a = sys.argv[1:]
    return a[a.index(nom) + 1] if nom in a else defaut


DEPUIS = arg("--depuis", "2026-12-14T06:00:00")      # semaine Ghost : remise le lundi 06:00
POSE = arg("--pose", "2026-12-15T14:44:46")          # pose du drapeau de bascule
L = []
p = L.append


def k(n):
    return "{:,}".format(int(n)).replace(",", " ")


def cout(e, s):
    return (e * FLASH[0] + s * FLASH[1]) / 1e6


def porte():
    chemin = os.path.join(E, "porte/logs/porte.jsonl")
    par_app = collections.defaultdict(lambda: [0, 0, 0, 0, 0])   # appels, ok, entrée, sortie, 429
    bq_role = collections.defaultdict(lambda: [0, 0, 0])
    heures = collections.Counter(); jetons_h = collections.Counter()
    gros, emp = [], collections.defaultdict(list)
    try:
        fh = open(chemin, encoding="utf-8", errors="replace")
    except Exception as e:
        p("porte.jsonl illisible : %s" % type(e).__name__); return
    for l in fh:
        try:
            d = json.loads(l)
        except Exception:
            continue
        ts = str(d.get("ts", ""))
        if ts < DEPUIS or not str(d.get("fournisseur", "")).startswith("ghost") or not d.get("inference"):
            continue
        t = d.get("tokens") or {}
        e, s = int(t.get("entree") or 0), int(t.get("sortie") or 0)
        a = par_app[d.get("appelant") or "inconnu"]
        a[0] += 1; a[1] += d.get("statut") == "ok"; a[2] += e; a[3] += s; a[4] += d.get("code") == 429
        if d.get("appelant") == "bascule_quota" and ts >= POSE:
            r = bq_role[(d.get("role") or "inconnu", "outils" if d.get("outils") else "sans outils")]
            r[0] += 1; r[1] += e; r[2] += s
            heures[ts[:13]] += 1; jetons_h[ts[:13]] += e + s
            gros.append((e + s, ts, e, s, d.get("role") or "inconnu"))
            if d.get("empreinte"):
                emp[d["empreinte"]].append(ts)
    p("1. TOUS LES APPELS À GHOST DEPUIS LE DÉBUT DE LA SEMAINE GHOST (%s), par appelant de la porte" % DEPUIS)
    p("   appelant | appels | réussis | refusés 429 | jetons entrée | jetons sortie | coût au prix flash")
    tot = [0, 0, 0, 0, 0]
    for n, a in sorted(par_app.items(), key=lambda x: -(x[1][2] + x[1][3])):
        p("   %s | %d | %d | %d | %s | %s | %.2f $" % (n, a[0], a[1], a[4], k(a[2]), k(a[3]), cout(a[2], a[3])))
        tot = [x + y for x, y in zip(tot, a)]
    p("   TOTAL | %d | %d | %d | %s | %s | %.2f $" % (tot[0], tot[1], tot[4], k(tot[2]), k(tot[3]), cout(tot[2], tot[3])))
    p("")
    p("2. APPELS « bascule_quota » DEPUIS LA POSE DU DRAPEAU (%s), par rôle déclaré à la porte" % POSE)
    for (r, o), v in sorted(bq_role.items(), key=lambda x: -(x[1][1] + x[1][2])):
        p("   %s, %s : %d appels, %s jetons entrée, %s sortie" % (r, o, v[0], k(v[1]), k(v[2])))
    p("")
    p("3. HEURES DE POINTE (bascule_quota, heure locale du VPS) : appels et jetons")
    for h, n in sorted(jetons_h.items(), key=lambda x: -x[1])[:8]:
        p("   %s h : %d appels, %s jetons" % (h.replace("T", " "), heures[h], k(n)))
    p("")
    p("4. LES 5 PLUS GROS APPELS bascule_quota")
    for tt, ts, e, s, r in sorted(gros, reverse=True)[:5]:
        p("   %s : %s jetons (%s entrée, %s sortie), rôle %s" % (ts, k(tt), k(e), k(s), r))
    p("")
    p("5. MÊME CORPS ENVOYÉ PLUSIEURS FOIS (empreinte identique, 3 fois ou plus) : boucles probables")
    bou = sorted(((len(v), x, v[0], v[-1]) for x, v in emp.items() if len(v) >= 3), reverse=True)
    for n, x, a, b in bou[:10]:
        p("   empreinte %s : %d fois, de %s à %s" % (x, n, a, b))
    if not bou:
        p("   aucun corps identique répété 3 fois")
    p("")


def hermes():
    db = os.path.join(H, "state.db")
    p("6. SESSIONS DE HERMES DEPUIS LA POSE (state.db) : le vrai programme derrière « bascule_quota »")
    try:
        c = sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=10)
        cols = [r[1] for r in c.execute("PRAGMA table_info(sessions)")]
    except Exception as e:
        p("   state.db illisible : %s" % type(e).__name__); return
    noms = {}
    try:
        for j in json.load(open(os.path.join(H, "cron/jobs.json"))).get("jobs", []):
            noms[str(j.get("id"))] = j.get("name") or j.get("prompt", "")[:50]
    except Exception:
        pass
    def col(*c_):
        return next((x for x in c_ if x in cols), None)
    c_deb = col("started_at", "created_at", "start_time")
    c_mod, c_src = col("model"), col("source", "platform")
    c_in, c_out = col("input_tokens", "total_input_tokens", "prompt_tokens"), col("output_tokens", "total_output_tokens", "completion_tokens")
    c_tit = col("title", "name")
    if not c_deb:
        p("   colonnes inattendues : %s" % ", ".join(cols)); return
    sel = ", ".join(x or "NULL" for x in ("id", c_deb, c_mod, c_src, c_in, c_out, c_tit))
    groupes = collections.defaultdict(lambda: [0, 0, 0]); top = []
    for sid, deb, mod, src, ti, to, tit in c.execute("SELECT %s FROM sessions" % sel):
        try:
            d = datetime.datetime.fromtimestamp(float(deb)) if isinstance(deb, (int, float)) else datetime.datetime.fromisoformat(str(deb)[:19])
        except Exception:
            continue
        if d.isoformat() < POSE:
            continue
        if mod and "glm" not in str(mod).lower() and "ghost" not in str(mod).lower():
            continue
        m = re.match(r"cron_([0-9a-f]+)", str(sid))
        qui = ("cron « %s »" % noms.get(m.group(1), m.group(1))) if m else "%s : %s" % (src or "?", str(tit or "sans titre")[:50])
        ti, to = int(ti or 0), int(to or 0)
        g = groupes[qui]; g[0] += 1; g[1] += ti; g[2] += to
        top.append((ti + to, d.isoformat(timespec="minutes"), qui))
    p("   programme | sessions | jetons entrée | jetons sortie")
    for q, g in sorted(groupes.items(), key=lambda x: -(x[1][1] + x[1][2]))[:25]:
        p("   %s | %d | %s | %s" % (q, g[0], k(g[1]), k(g[2])))
    p("   5 plus grosses sessions :")
    for tt, d, q in sorted(top, reverse=True)[:5]:
        p("   %s %s : %s jetons" % (d, q, k(tt)))


if __name__ == "__main__":
    p("RELEVÉ DE CONSOMMATION GLM (écrit %s, rôle bascule_glm de GitOps)" % datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z"))
    p("Coût recalculé au vrai prix du flash (0,20 $ entrée, 0,80 $ sortie par million de jetons).")
    p("")
    porte(); hermes()
    t = "\n".join(L) + "\n"
    s = arg("--sortie", None)
    if s:
        open(s, "w", encoding="utf-8").write(t)
    print(t, end="")
