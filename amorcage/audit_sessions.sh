# Audit des sessions Hermes (Ocyan 16/12 16:11) : retrouver chaque module, dépôt, outil ou service nommé dans les
# sessions (messages d'Ocyan, réponses de Hermes, commandes lancées par Hermes), pour sortir ceux jamais suivis.
# LECTURE SEULE : bases ouvertes en mode=ro, rien n'est arrêté, installé, modifié ni supprimé. Pas de sudo.
# Basse priorité (nice 19, ionice idle) parce que le VPS est chargé.
# Sortie : ~/empire-ia/etat/audit_sessions_modules.txt (lu ensuite par le connecteur) + résumé à l'écran.
E=~/empire-ia/etat; mkdir -p "$E"; O="$E/audit_sessions_modules.txt"
echo "audit des sessions lancé $(date -u +%FT%TZ) (lecture seule, basse priorité)"
nice -n 19 ionice -c3 python3 -I - "$O" <<'PY'
import glob, json, os, re, sqlite3, sys, time
from collections import defaultdict
O = sys.argv[1]; H = os.path.expanduser("~")
BASES = [f"{H}/.hermes/state.db", f"{H}/.hermes/kanban.db", f"{H}/.hermes/projects.db"]
FICHIERS = sorted(glob.glob(f"{H}/.hermes/memories/**/*.md", recursive=True)) + [f"{H}/.hermes/.hermes_history", f"{H}/empire-ia/JOURNAL.md"]
MAX_CELLULE = 300_000

# --- motifs ---
GH = re.compile(r"github\.com/([A-Za-z0-9][\w.-]{0,38})/([A-Za-z0-9][\w.-]{0,99})")
OR = re.compile(r"(?<![\w./~@:-])([A-Za-z0-9][\w-]{0,38})/([A-Za-z0-9][\w.-]{1,99})(?![\w/])")
INDICE = re.compile(r"★|\bstars?\b|étoiles|github|\brepo\b|dépôt|licen[cs]e|\bMIT\b|Apache|\bfork", re.I)
ETOILE = re.compile(r"\b((?:[A-Z][\w.+-]*\s)?[A-Za-z][\w.+-]*)\s*[(\[]?\s*(?:[\w.-]+/[\w.-]+[ ,;]*)?★\s*([\d][\d.,]*\s?k?)")
INSTALL = re.compile(r"(?:\b(?:pip3?|pipx|uv(?: pip| tool)?|poetry|cargo|brew|gem|helm(?: repo)?|go)\s+(?:install|add)|\bnpm\s+(?:i|install|add)|\b(?:npx|uvx|bunx)|\bdocker\s+pull|\bapt(?:-get)?\s+install|\bhermes\s+(?:skills?|plugins?|mcp)\s+(?:install|add)|\bclaude\s+mcp\s+add)\s+((?:-{1,2}[\w-]+\s+){0,4})([@\w][\w@/.:+=<>~-]{1,80})")
MCP = re.compile(r"\b((?:[a-z0-9]+-)+mcp(?:-server)?|mcp-(?:server-)?[a-z0-9][a-z0-9-]{1,40}|[a-z0-9-]+_mcp)\b")
CHEMIN = {"home","usr","etc","var","tmp","mnt","opt","bin","lib","api","v1","v2","docs","src","scripts","etat","empire-ia","hermes",
          "duet","config","logs","local","share","cache","skills","plugins","sessions","memories","services","vole","infra","outils",
          "tools","runtime","state","data","test","tests","node_modules","site-packages","dist","build","raw","blob","tree","main",
          "and","or","et","ou","oui","non","yes","no","input","output","read","write","on","off","jour","semaine","min","max","owner",
          "user","users","chat","completions","models","http","https","www","refs","heads","origin","to","from","la","le","les","un"}
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{4})[A-Za-z0-9_-]+|((?:api[_-]?key|token|secret|password|passwd|authorization|bearer)[\"' :=]+)[^ ,\"']+|[A-Za-z0-9+/_=-]{28,}", re.I)
def masque(t): return SECRET.sub(lambda m: (m.group(1) or m.group(2) or "") + "…", t)

agg = {}
def note(kind, name, role, src, sess, ts, texte, pos):
    name = name.strip(" .,;:)(\"'`").rstrip(".")
    if len(name) < 2 or re.fullmatch(r"[\d\W_]+", name): return
    if kind == "installe" and name.lower() in CHEMIN | {"dans", "url", "github", "gh", "des", "du", "ce", "ça", "pour", "avec", "sur"}: return
    k = (kind, name.lower())
    a = agg.get(k)
    if a is None:
        a = agg[k] = {"kind": kind, "name": name, "roles": defaultdict(int), "sessions": set(), "first": None, "last": None,
                      "src": src, "sess": sess, "extrait": None, "extrait_role": None}
    a["roles"][role] += 1
    if sess: a["sessions"].add(sess)
    if ts:
        if a["first"] is None or ts < a["first"]: a["first"], a["src"], a["sess"] = ts, src, sess
        if a["last"] is None or ts > a["last"]: a["last"] = ts
    if role != "outil" and (a["extrait"] is None or a["extrait_role"] == "outil"):
        a["extrait"] = masque(texte[max(0, pos - 90): pos + 110].replace("\n", " ").replace("\t", " ")); a["extrait_role"] = role
    elif a["extrait"] is None:
        a["extrait"] = masque(texte[max(0, pos - 90): pos + 110].replace("\n", " ").replace("\t", " ")); a["extrait_role"] = role

def analyse(texte, role, src, sess, ts):
    if not texte: return
    if len(texte) > MAX_CELLULE: texte = texte[:MAX_CELLULE]
    for m in GH.finditer(texte):
        repo = m.group(2)
        repo = re.sub(r"\.git$", "", repo)
        if m.group(1).lower() in {"orgs", "settings", "apps", "marketplace", "features", "topics", "search", "login", "sponsors"}: continue
        note("depot", f"{m.group(1)}/{repo}", role, src, sess, ts, texte, m.start())
    if role != "outil":
        for m in OR.finditer(texte):
            o, r = m.group(1), m.group(2)
            if o.lower() in CHEMIN or r.lower() in CHEMIN or o.isdigit() or r.isdigit() or "." in o: continue
            if re.fullmatch(r"[\d.,:hHkKmM%-]+", o + r): continue
            if INDICE.search(texte[max(0, m.start() - 80): m.end() + 80]):
                note("depot", f"{o}/{r}", role, src, sess, ts, texte, m.start())
        for m in ETOILE.finditer(texte):
            note("etoile", m.group(1), role, src, sess, ts, texte, m.start())
        for m in MCP.finditer(texte):
            note("mcp", m.group(1), role, src, sess, ts, texte, m.start())
    for m in INSTALL.finditer(texte):
        note("installe", m.group(2), role, src, sess, ts, texte, m.start())

def en_ts(v):
    if v is None: return None
    if isinstance(v, (int, float)):
        v = float(v); v = v / 1000 if v > 1e12 else v
        return time.strftime("%Y-%m-%d %H:%M", time.gmtime(v)) if v > 1e9 else None
    s = str(v); return s[:16].replace("T", " ") if re.match(r"\d{4}-\d\d-\d\d", s) else None

def role_de(r):
    r = (r or "").lower()
    return {"user": "ocyan", "human": "ocyan", "assistant": "hermes", "tool": "outil", "function": "outil", "system": "systeme"}.get(r, r or "?")

stats, titres = [], {}
OMBRE = re.compile(r"_(content|data|idx|docsize|config)$")
for b in BASES:
    if not os.path.exists(b): stats.append(f"{b} : absent"); continue
    try:
        c = sqlite3.connect(f"file:{b}?mode=ro", uri=True, timeout=30); c.text_factory = lambda x: x.decode("utf-8", "replace")
        tables = [r[0] for r in c.execute("select name from sqlite_master where type='table'")]
        virt = {r[0] for r in c.execute("select name from sqlite_master where type='table' and sql like 'CREATE VIRTUAL%'")}
    except Exception as e:
        stats.append(f"{b} : ouverture impossible ({e})"); continue
    for t in tables:
        if t in virt or OMBRE.search(t) or t.startswith("sqlite_"): continue
        cols = [(r[1], (r[2] or "").upper()) for r in c.execute(f'pragma table_info("{t}")')]
        noms = [n for n, _ in cols]
        sc = next((n for n in noms if n in ("session_id", "session", "conversation_id")), None)
        tc = next((n for n in noms if n in ("timestamp", "created_at", "ts", "time", "started_at", "updated_at")), None)
        rc = next((n for n in noms if n == "role"), None)
        txt = [n for n, ty in cols if ("TEXT" in ty or ty == "" or "JSON" in ty) and n not in (sc, tc, rc, "id")]
        if t == "sessions" and "title" in noms and "id" in noms:
            for i, ti in c.execute('select id, title from sessions'): titres[i] = (ti or "")[:80]
        if not txt: continue
        sel = ", ".join(f'"{n}"' for n in ([sc or "rowid", tc or "NULL", rc or "NULL"] + txt))
        n = 0
        try:
            for row in c.execute(f'select {sel} from "{t}"'):
                n += 1; sess, ts, role = row[0] if sc else f"{os.path.basename(b)}:{t}", en_ts(row[1]), row[2]
                for nom, val in zip(txt, row[3:]):
                    if not isinstance(val, str) or len(val) < 4: continue
                    ro = "hermes-commande" if nom in ("tool_calls", "api_content") and rc else role_de(role) if rc else os.path.basename(b)
                    if nom in ("reasoning_content", "reasoning_details"): ro = "hermes-pensee"
                    analyse(val, ro, f"{os.path.basename(b)}:{t}", sess, ts)
        except Exception as e:
            stats.append(f"{b}:{t} : lecture interrompue ({e})")
        stats.append(f"{os.path.basename(b)}:{t} : {n} lignes ({', '.join(txt[:8])})")
    c.close()
for f in FICHIERS:
    if not os.path.exists(f): continue
    try: s = open(f, encoding="utf-8", errors="replace").read()
    except Exception as e: stats.append(f"{f} : {e}"); continue
    if f.endswith(".hermes_history"):   # blocs « # date » + lignes « +texte » = messages d'Ocyan dans le terminal
        for blk in re.split(r"\n(?=# \d{4}-\d\d-\d\d )", s):
            m = re.match(r"# (\d{4}-\d\d-\d\d \d\d:\d\d)", blk)
            analyse(blk, "ocyan", "hermes_history", "terminal", m.group(1) if m else None)
    else:
        analyse(s, "fichier", f.replace(H, "~"), os.path.basename(f), en_ts(os.path.getmtime(f)))
    stats.append(f"{f.replace(H, '~')} : {len(s)} caractères")

DISCUTE = ("ocyan", "hermes", "hermes-commande", "hermes-pensee", "fichier", "systeme")
def ligne(a):
    r = a["roles"]; rr = " ".join(f"{k}={v}" for k, v in sorted(r.items()))
    sid = a["sess"] or ""
    return "\t".join([a["kind"], a["name"], a["first"] or "?", a["last"] or "?", str(len(a["sessions"])), rr,
                      sid[:40], titres.get(sid, "")[:60].replace("\t", " "), a["src"], (a["extrait"] or "")[:200]])
items = sorted(agg.values(), key=lambda a: (a["kind"], a["first"] or "9"))
disc = [a for a in items if any(a["roles"].get(k) for k in DISCUTE)]
outil = sorted([a for a in items if a not in disc and a["kind"] == "depot"], key=lambda a: -sum(a["roles"].values()))[:400]
with open(O, "w") as f:
    f.write(f"# audit des sessions Hermes {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} (lecture seule)\n")
    f.write("# colonnes : type\tnom\tpremière mention\tdernière\tnb sessions\tqui l'a nommé (nombre)\tsession de la 1re mention\ttitre\tsource\textrait\n")
    f.write("## sources lues\n" + "\n".join(stats) + "\n")
    f.write(f"## nommés par Ocyan, Hermes ou une commande de Hermes : {len(disc)}\n")
    for a in disc: f.write(ligne(a) + "\n")
    f.write(f"## dépôts vus seulement dans des résultats d'outils (recherches) : {len(outil)} (les 400 plus fréquents)\n")
    for a in outil: f.write(ligne(a) + "\n")
print("\n".join(stats[-12:]))
print(f"nommés dans les échanges : {len(disc)} ; dépôts vus seulement dans des recherches : {len(outil)}")
print(f"fichier : {O} ({os.path.getsize(O)} octets)")
PY
echo "audit fini $(date -u +%FT%TZ)"
