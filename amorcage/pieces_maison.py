#!/usr/bin/env python3
"""Inventaire des pièces maison d'une machine (lot zero_maison, 17/12). Lecture seule.

Ce script est lui-même un outil ponctuel du bloc : osquery + Conftest le remplacent dès qu'osquery est en service.

Une pièce maison = un script écrit par nous (pas un module officiel installé par pip, npm, apt ou un binaire publié).
Pour chaque pièce : ce qu'elle faisait, le module officiel qui la remplace (docs/PIECES_MAISON.md) et son statut :
  depot   : livrée par le dépôt GitOps (retirée du dépôt au lot de son remplaçant, sinon ansible-pull la remet)
  bloquee : appelée par une unité officielle, par Hermes (config, cron, skills) ou garde un accès ; gardée ce passage
  active  : lancée par une unité maison ou un cron ; arrêtée puis supprimée
  ponctuelle : rien ne la lance ; supprimée
  hermes  : crochet ou plugin maison branché dans Hermes (~/.hermes/agent-hooks, plugins écrits par « Empire IA »,
            commandes des crochets de ~/.hermes/config.yaml) ; jamais supprimé par ce script, listé avec son
            remplaçant (17/12, relais Squelette : jev_pre_llm n'était pas compté)
Sortie : un JSON (argument --sortie).
"""
import argparse, fnmatch, json, os, re, socket, subprocess

HOME = os.path.expanduser("~")
RACINES_FICHIERS = [
    os.path.join(HOME, "empire-ia/scripts"),
    os.path.join(HOME, "empire-ia/services"),
    os.path.join(HOME, ".config/empire"),
    os.path.join(HOME, ".local/libexec/empire-ia"),
    os.path.join(HOME, ".hermes/scripts"),
    os.path.join(HOME, ".local/bin"),
    os.path.join(HOME, ".hermes/agent-hooks"),
    os.path.join(HOME, ".hermes/plugins"),
]
RACINES_HERMES = (os.path.join(HOME, ".hermes/agent-hooks"), os.path.join(HOME, ".hermes/plugins"))
EXTS = (".py", ".sh", ".mjs", ".js", ".ps1", ".bash")
IGNORE_DIRS = {"node_modules", ".venv", "venv", "site-packages", "__pycache__", ".git", "dist", "build"}
PREFIXES_MAISON = [os.path.join(HOME, p) for p in ("empire-ia/", ".config/empire/", ".local/libexec/empire-ia/",
                                                   ".hermes/scripts/", ".local/bin/claude-tache",
                                                   ".hermes/agent-hooks/")]


def plugin_maison(racine_plugin):
    """Vrai si le plugin Hermes a été écrit par nous (plugin.yaml : author Empire IA)."""
    try:
        return re.search(r"^author:\s*\"?Empire IA", open(os.path.join(racine_plugin, "plugin.yaml")).read(), re.M) is not None
    except OSError:
        return False


def crochets_hermes():
    """Chemins des fichiers maison lancés par les crochets de ~/.hermes/config.yaml (hors /usr)."""
    try:
        t = open(os.path.join(HOME, ".hermes/config.yaml"), errors="replace").read()
    except OSError:
        return set()
    out = set()
    for cmd in re.findall(r"^\s*-?\s*command:\s*(.+)$", t, re.M):
        for mot in cmd.split():
            ch = os.path.expanduser(mot.strip("'\""))
            if os.path.isabs(ch) and os.path.isfile(ch) and not ch.startswith("/usr/") \
                    and any(ch.startswith(x) for x in PREFIXES_MAISON):
                out.add(ch)
    return out


def sh(args, timeout=30):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ""


def est_texte_script(p):
    try:
        with open(p, "rb") as f:
            debut = f.read(400)
    except Exception:
        return False
    if b"\0" in debut:
        return False
    return debut.startswith(b"#!") or p.endswith(EXTS)


def point_entree_officiel(p):
    """Point d'entrée créé par pip ou pipx (from x import main; sys.exit(main())) : module officiel."""
    try:
        t = open(p, errors="replace").read(800)
    except Exception:
        return False
    return bool(re.search(r"^from [\w.]+ import \w+", t, re.M) and "sys.exit(" in t and len(t) < 700)


def fichiers_maison():
    out = []
    for racine in RACINES_FICHIERS:
        if not os.path.isdir(racine):
            continue
        for d, sous, fichiers in os.walk(racine):
            sous[:] = [s for s in sous if s not in IGNORE_DIRS]
            for f in fichiers:
                p = os.path.join(d, f)
                if os.path.islink(p) or not os.path.isfile(p):
                    continue
                if racine.endswith(".local/bin"):
                    if not est_texte_script(p) or point_entree_officiel(p):
                        continue
                    if not (f.startswith("claude-tache") or "empire" in open(p, errors="replace").read(4000)):
                        continue
                elif racine.endswith("services"):
                    if not f.endswith(EXTS):
                        continue
                elif racine.endswith("agent-hooks"):
                    if ".bak" in f or not f.endswith(EXTS):
                        continue
                elif racine.endswith(os.path.join(".hermes", "plugins")):
                    plugin = os.path.join(racine, os.path.relpath(d, racine).split(os.sep)[0])
                    if not f.endswith(EXTS) or not plugin_maison(plugin):
                        continue
                elif racine.endswith("scripts") or racine.endswith("empire") or racine.endswith("empire-ia"):
                    pass
                out.append(p)
    return sorted(set(out) | crochets_hermes())


def tableau(chemin):
    lignes = []
    for l in open(chemin, encoding="utf-8"):
        m = re.match(r"^\| `([^`]+)` \| ([^|]*) \| ([^|]*) \| ([^|]*) \|", l)
        if m:
            lignes.append([x.strip() for x in m.groups()])
    return lignes


def famille(nom, tab):
    for motif, fonction, remplacant, sonde in tab:
        if fnmatch.fnmatch(nom, motif):
            return {"motif": motif, "fonction": fonction, "remplacant": remplacant, "sonde": sonde}
    return {"motif": "*", "fonction": "(à décrire)", "remplacant": "à désigner", "sonde": "-"}


def unites():
    res = []
    for l in sh(["systemctl", "--user", "list-unit-files", "--type=service", "--type=timer", "--no-legend",
                 "--plain"]).splitlines():
        parts = l.split()
        if not parts:
            continue
        nom = parts[0]
        if "@" in nom and nom.endswith("@.service"):
            continue
        props = {}
        for ligne in sh(["systemctl", "--user", "show", nom, "-p", "ExecStart", "-p", "ExecStartPre", "-p",
                         "ExecStartPost", "-p", "ExecStopPost", "-p", "FragmentPath", "-p", "Description", "-p",
                         "ActiveState", "-p", "UnitFileState", "-p", "Triggers", "-p", "Unit", "-p",
                         "MainPID"]).splitlines():
            if "=" in ligne:
                k, v = ligne.split("=", 1)
                props[k] = (props.get(k, "") + " " + v).strip()
        res.append({"nom": nom, **props})
    return res


def chemins_dans(texte):
    return set(re.findall(r"(/home/[^\s;'\"{}]+|~/[^\s;'\"{}]+|%h/[^\s;'\"{}]+)", texte or ""))


def normalise(c):
    c = c.replace("%h", HOME)
    return os.path.expanduser(c)


def argv_principal(execstart):
    m = re.search(r"path=([^ ;]+) ; argv\[\]=([^;]*);", execstart or "")
    if not m:
        return []
    return [m.group(1)] + m.group(2).split()


def references_hermes():
    refs = {}
    cibles = [os.path.join(HOME, ".hermes/config.yaml"), os.path.join(HOME, ".hermes/cron"),
              os.path.join(HOME, ".hermes/skills"), os.path.join(HOME, ".hermes/hooks")]
    for c in cibles:
        fichiers = []
        if os.path.isfile(c):
            fichiers = [c]
        elif os.path.isdir(c):
            for d, sous, fs in os.walk(c):
                sous[:] = [s for s in sous if s not in IGNORE_DIRS]
                fichiers += [os.path.join(d, f) for f in fs if os.path.getsize(os.path.join(d, f)) < 2_000_000]
        for f in fichiers:
            try:
                t = open(f, errors="replace").read()
            except Exception:
                continue
            for ch in chemins_dans(t):
                refs.setdefault(normalise(ch), set()).add(f.replace(HOME, "~"))
            for nom in re.findall(r"scripts/([\w.-]+\.(?:py|sh|mjs))", t):
                refs.setdefault("NOM:" + nom, set()).add(f.replace(HOME, "~"))
    return refs


def unites_acces():
    """Unités qui gardent l'accès de Claude (connecteur MCP 8765, cloudflared, pont claude-rc)."""
    garde = set()
    for l in sh(["ss", "-ltnpH"]).splitlines():
        if ":8765 " not in l and ":8642 " not in l:
            continue
        for pid in re.findall(r"pid=(\d+)", l):
            try:
                cg = open("/proc/%s/cgroup" % pid).read()
            except Exception:
                continue
            m = re.search(r"/([\w@.\-]+\.service)", cg)
            if m:
                garde.add(m.group(1))
    return garde


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tableau", required=True)
    ap.add_argument("--depot", required=True, help="clone du dépôt GitOps (pour savoir ce qu'il livre)")
    ap.add_argument("--sortie", required=True)
    a = ap.parse_args()
    tab = tableau(a.tableau)
    depot_noms = set()
    for d, sous, fs in os.walk(os.path.join(a.depot, "roles")):
        if "/files" in d.replace(a.depot, ""):
            depot_noms.update(f for f in fs if f.endswith(EXTS))
    fichiers = fichiers_maison()
    fset = set(fichiers)
    us = unites()
    acces = unites_acces()
    acces |= {u["nom"] for u in us if u["nom"].startswith(("claude-rc", "cloudflared", "empire-mcp"))}

    # Unités maison : leur programme principal est une pièce maison ou vit dans nos dossiers.
    unites_depot = set()
    for d, sous, fs in os.walk(os.path.join(a.depot, "roles")):
        for f in fs:
            if f.endswith((".yml", ".j2")):
                try:
                    unites_depot.update(re.findall(r"([\w@.-]+\.(?:service|timer))", open(os.path.join(d, f), errors="replace").read()))
                except Exception:
                    pass
    maison_u, officielles = [], []
    for u in us:
        argv = [normalise(x) for x in argv_principal(u.get("ExecStart", ""))]
        if u["nom"].endswith(".timer"):
            continue
        est_maison = any(x in fset or (any(x.startswith(p) for p in PREFIXES_MAISON) and est_texte_script(x)
                                       and not (set(x.split("/")) & IGNORE_DIRS)) for x in argv[:3])
        # 17/12 : une unité posée par le dépôt GitOps (son programme est livré par roles/*/files, ou son nom est
        # déclaré dans le dépôt) n'est jamais maison : ansible-pull la gère. Le lot zéro maison du 17/12 09:14 en
        # avait arrêté (empire-eau, models-dev, empire-preuves, empire-garde-ghost) ; ansible-pull les a remises.
        if any(os.path.basename(x) in depot_noms for x in argv[:3]) or u["nom"] in unites_depot:
            est_maison = False
        (maison_u if est_maison else officielles).append(u)
    noms_maison = {u["nom"] for u in maison_u}
    for u in us:
        if u["nom"].endswith(".timer"):
            svc = (u.get("Triggers") or u.get("Unit") or "").split()
            if any(s in noms_maison for s in svc):
                maison_u.append(u)

    # Qui appelle quoi.
    appel_officiel = {}
    for u in officielles:
        txt = " ".join(u.get(k, "") for k in ("ExecStart", "ExecStartPre", "ExecStartPost", "ExecStopPost"))
        frag = u.get("FragmentPath", "")
        try:
            txt += open(frag).read() if frag else ""
        except Exception:
            pass
        for ch in chemins_dans(txt):
            appel_officiel.setdefault(normalise(ch), set()).add(u["nom"])
    appel_maison = {}
    for u in maison_u:
        frag = u.get("FragmentPath", "")
        txt = " ".join(u.get(k, "") for k in ("ExecStart", "ExecStartPre", "ExecStartPost", "ExecStopPost"))
        try:
            txt += open(frag).read() if frag else ""
        except Exception:
            pass
        for ch in chemins_dans(txt):
            appel_maison.setdefault(normalise(ch), set()).add(u["nom"])
    cron = sh(["crontab", "-l"])
    cron_maison = [l for l in cron.splitlines() if l.strip() and not l.lstrip().startswith("#")
                   and any(f in l or f.replace(HOME, "~") in l for f in fichiers)]
    for l in cron_maison:
        for ch in chemins_dans(l):
            appel_maison.setdefault(normalise(ch), set()).add("cron")
    hermes = references_hermes()
    branches_hermes = crochets_hermes()

    pieces = []
    for f in fichiers:
        nom = os.path.basename(f)
        fam = famille(nom, tab)
        par_officiel = sorted(appel_officiel.get(f, set()))
        par_hermes = sorted(hermes.get(f, set()) | hermes.get("NOM:" + nom, set()))
        par_maison = sorted(appel_maison.get(f, set()))
        if set(par_maison) & acces:
            statut, raison = "bloquee", "garde l'accès de Claude ou le pont Duet (" + ", ".join(sorted(set(par_maison) & acces)) + ")"
        elif f in branches_hermes or f.startswith(RACINES_HERMES):
            statut, raison = "hermes", "crochet ou plugin maison branché dans Hermes (listé, jamais supprimé ici)"
        elif nom in depot_noms:
            statut, raison = "depot", "livrée par le dépôt GitOps"
        elif par_officiel:
            statut, raison = "bloquee", "appelée par l'unité " + ", ".join(par_officiel)
        elif par_hermes:
            statut, raison = "bloquee", "appelée par Hermes (" + ", ".join(par_hermes[:3]) + ")"
        elif par_maison:
            statut, raison = "active", "lancée par " + ", ".join(par_maison)
        else:
            statut, raison = "ponctuelle", "rien ne la lance"
        pieces.append({"chemin": f, "nom": nom, "statut": statut, "raison": raison, **fam})

    # Ce qu'une pièce gardée importe ou appelle reste aussi, sinon elle casse (fermeture transitive).
    par_chemin = {p["chemin"]: p for p in pieces}
    par_dossier_nom = {}
    for p in pieces:
        par_dossier_nom.setdefault(os.path.dirname(p["chemin"]), {})[p["nom"]] = p
    change = True
    while change:
        change = False
        for p in pieces:
            if p["statut"] not in ("depot", "bloquee", "hermes"):
                continue
            try:
                t = open(p["chemin"], errors="replace").read()
            except Exception:
                continue
            voisins = par_dossier_nom.get(os.path.dirname(p["chemin"]), {})
            noms = {m + ".py" for m in re.findall(r"^\s*(?:from|import)\s+([\w]+)", t, re.M)}
            noms |= set(re.findall(r"([\w.-]+\.(?:py|sh|mjs))", t))
            cibles = [voisins[n] for n in noms if n in voisins]
            cibles += [par_chemin[normalise(c)] for c in chemins_dans(t) if normalise(c) in par_chemin]
            for q in cibles:
                if q is not p and q["statut"] in ("active", "ponctuelle"):
                    q["statut"], q["raison"] = "bloquee", "utilisée par " + p["nom"] + " (gardée)"
                    change = True
    sortie = {
        "machine": socket.gethostname(),
        "pieces": pieces,
        "unites_maison": [{"nom": u["nom"], "description": u.get("Description", ""), "actif": u.get("ActiveState", ""),
                           "fichier": u.get("FragmentPath", ""), "garde_acces": u["nom"] in acces}
                          for u in maison_u],
        "cron_maison": cron_maison,
    }
    with open(a.sortie, "w") as fo:
        json.dump(sortie, fo, ensure_ascii=False, indent=1)
    n = {}
    for p in pieces:
        n[p["statut"]] = n.get(p["statut"], 0) + 1
    print("INVENTAIRE_OK %s fichiers=%d unites=%d cron=%d %s" % (sortie["machine"], len(pieces), len(maison_u),
                                                                 len(cron_maison), json.dumps(n)))


if __name__ == "__main__":
    main()
