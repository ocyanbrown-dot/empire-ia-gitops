#!/usr/bin/env python3
"""Géré par Ansible (empire-ia-gitops, rôle bascule_glm). Lancé chaque minute (empire-garde-ghost.timer).

1. QUOTA GHOST EN DIRECT : GET 127.0.0.1:5799/ghost/v1/usage par la porte (appelant « sonde », lecture sans inférence).
   Écrit etat/ghost_quota.json, pointe la sonde Gatus « ghost-quota-semaine » (rouge à 95 % ou illisible) et envoie
   une alerte ntfy sur l'iPhone d'Ocyan au premier passage de 80 % puis de 95 % de la semaine (une fois par seuil et
   par semaine).
2. GARDE GLM : compte les MÊMES appels que le journal de la porte (porte/logs/porte.jsonl, lecture incrémentale),
   coût au vrai prix du flash. Avant : garde_glm.py vivait dans LiteLLM, arrêté le 16/12, et ne comptait plus rien.
   Barrière 2 derrière la barrière officielle (budgets agentgateway, budget_passerelle.py). Coupure nette de l'appelant
   bascule_quota au premier de : plafond du jour en jetons (GARDE_PLAFOND_JOUR_JETONS, posé par le rôle), plafond du
   jour en $ (config/budget_glm.json : budget_bascule_jour_usd), ou GARDE_COUPURE_SEMAINE_PCT de la semaine Ghost
   (60 % depuis le 17/12 ; avant 95 %, trop tard : 97,9 % de la semaine partis en bascule le 16/12). Coupure : bascule_quota (fichier etat/garde_glm_coupure.json, lu par bascule_glm.py, qui retire le drapeau ;
   la porte refuse alors bascule_quota) + alerte ntfy immédiate. Les appelants de production (tos_production...)
   ne sont jamais coupés par la garde : la fin de la semaine leur reste.
Usage : garde_ghost.py            passage normal (minuterie d'une minute)
        garde_ghost.py essai-regles --sortie F   règles de coupure du 17/12, sans réseau ni ntfy (chaque passage)
        garde_ghost.py essai --sortie F   essai synthétique : dossier jetable, plafond 1 $, deux faux appels
                                          bascule_quota à 0,90 $ -> la garde doit couper et envoyer UNE vraie alerte ntfy
                                          marquée ESSAI ; écrit le verdict dans F, code 1 si la garde n'a pas coupé."""
import datetime, json, os, subprocess, sys, time, urllib.request
try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:  # Python sans base de fuseaux : l'heure reste lisible, marquée UTC
    ET = None

E = os.environ.get("GARDE_RACINE") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREFIXE = os.environ.get("GARDE_PREFIXE", "")
ETAT = os.path.join(E, "etat")
PORTE = os.environ.get("GARDE_PORTE_JOURNAL") or os.path.join(E, "porte/logs/porte.jsonl")
NTFY_ENV = os.path.expanduser("~/.config/empire/ntfy.env")
POINTEUR = os.path.expanduser("~/.config/empire/gatus_pointer.sh")
FLASH = (0.2, 0.8)
SEUILS = (80, 95)  # alertes ntfy de la semaine ; Gatus ghost-quota-semaine rouge au 2e
COUPURE_SEMAINE = float(os.environ.get("GARDE_COUPURE_SEMAINE_PCT") or 60)
PLAFOND_JOUR_JETONS = int(os.environ.get("GARDE_PLAFOND_JOUR_JETONS") or 0) or None
USAGE_FICHIER = os.environ.get("GARDE_USAGE_FICHIER")  # essai seulement : réponse de /v1/usage lue dans ce fichier
JOURS = ("lun", "mar", "mer", "jeu", "ven", "sam", "dim")


def lire(p, d=None):
    try:
        return json.load(open(p))
    except Exception:
        return {} if d is None else d


def ecrire(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    t = p + ".tmp%d" % os.getpid()
    json.dump(d, open(t, "w"), ensure_ascii=False, indent=1)
    os.replace(t, p)


def env(p):
    out = {}
    try:
        for l in open(p):
            if "=" in l and not l.lstrip().startswith("#"):
                k, v = l.strip().split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    except Exception:
        pass
    return out


def ntfy(titre, texte, prio="high"):
    e = env(NTFY_ENV)
    url = (e.get("NTFY_LOCAL") or e.get("NTFY_URL") or "").rstrip("/")
    if not url or not e.get("NTFY_TOPIC"):
        return "ntfy non configuré"
    titre = PREFIXE + titre
    rq = urllib.request.Request("%s/%s" % (url, e["NTFY_TOPIC"]), data=texte.encode(), method="POST",
                                headers={"Title": titre.encode("utf-8").decode("latin-1", "replace"), "Priority": prio, "Tags": "warning"})
    if e.get("NTFY_USER"):
        import base64
        rq.add_header("Authorization", "Basic " + base64.b64encode(("%s:%s" % (e["NTFY_USER"], e.get("NTFY_PASS", ""))).encode()).decode())
    try:
        urllib.request.urlopen(rq, timeout=10).read()
        return "envoyée"
    except Exception as x:
        return "échec %s" % type(x).__name__


def jeton_gatus():
    """Même recherche que les lots 9b : la valeur n'est jamais affichée ni écrite."""
    import glob
    for f in sorted(glob.glob(os.path.expanduser("~/.config/empire/*"))) + [os.path.join(E, "services/gatus/.env")] + \
            sorted(glob.glob(os.path.join(E, "services/gatus/*.env"))):
        v = env(f).get("GATUS_TOKEN") or env(f).get("export GATUS_TOKEN")
        if v:
            return v
    return os.environ.get("EMPIRE_GATUS_TOKEN", "")


def gatus(cle, ok, raison=""):
    """Sonde externe Gatus (groupe_nom), poussée à chaque passage : battement de 5 min, rouge sinon."""
    if os.environ.get("GARDE_SANS_GATUS"):
        return "sauté (essai)"
    j = jeton_gatus()
    if not j:
        return "jeton Gatus introuvable"
    import urllib.parse
    q = urllib.parse.urlencode({"success": "true" if ok else "false", "error": "" if ok else raison[:180]})
    rq = urllib.request.Request("http://127.0.0.1:8090/api/v1/endpoints/%s/external?%s" % (cle, q), method="POST",
                                headers={"Authorization": "Bearer " + j})
    try:
        urllib.request.urlopen(rq, timeout=10).close()
        return "ok"
    except urllib.error.HTTPError as x:
        return "code %d" % x.code
    except Exception as x:
        return "injoignable %s" % type(x).__name__


def fenetres(d, chemin=""):
    """Toutes les fenêtres (utilisé, limite) trouvées dans la réponse de /v1/usage, quelle que soit sa forme exacte."""
    out = []
    if isinstance(d, dict):
        u = next((d[k] for k in ("used", "usage", "consumed", "units_used", "used_units", "tokens_used") if isinstance(d.get(k), (int, float))), None)
        lim = next((d[k] for k in ("limit", "total", "quota", "max", "units_limit", "limit_units", "allowance", "cap") if isinstance(d.get(k), (int, float))), None)
        pct = next((d[k] for k in ("percent", "pct", "percentage", "used_percent", "utilization") if isinstance(d.get(k), (int, float))), None)
        reset = next((d[k] for k in ("reset", "resets_at", "reset_at", "period_end", "ends_at") if d.get(k)), None)
        if (u is not None and lim) or pct is not None:
            p = pct if pct is not None else 100.0 * u / lim
            if pct is not None and pct <= 1 and (u is None or lim is None):
                p = pct * 100 if pct <= 1 and "util" in "".join(d.keys()) else pct
            out.append({"fenetre": chemin or "racine", "utilise": u, "limite": lim, "pct": round(float(p), 2), "reset": reset})
        for k, v in d.items():
            out += fenetres(v, (chemin + "." + k) if chemin else k)
    elif isinstance(d, list):
        for i, v in enumerate(d):
            out += fenetres(v, "%s[%d]" % (chemin, i))
    return out


def quota_ghost():
    if USAGE_FICHIER:
        brut = lire(USAGE_FICHIER)
        f = fenetres(brut)
        return {"maj": "essai", "code": 200, "semaine": next((x for x in f if "week" in x["fenetre"].lower()), None), "fenetres": f}
    rq = urllib.request.Request("http://127.0.0.1:5799/ghost/v1/usage", headers={"X-Porte-Appelant": "sonde"})
    t = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    try:
        r = urllib.request.urlopen(rq, timeout=20)
        brut = json.loads(r.read())
        code = r.status
    except urllib.error.HTTPError as x:
        return {"maj": t, "code": x.code, "erreur": x.read()[:300].decode("utf-8", "replace")}
    except Exception as x:
        return {"maj": t, "code": None, "erreur": "%s : %s" % (type(x).__name__, str(x)[:200])}
    f = fenetres(brut)
    sem = next((x for x in f if any(m in x["fenetre"].lower() for m in ("week", "semaine", "7d", "seven"))), None)
    return {"maj": t, "code": code, "semaine": sem, "fenetres": f, "cles": sorted(brut.keys()) if isinstance(brut, dict) else None,
            "plan": brut.get("plan") if isinstance(brut, dict) else None}


def heure_reset(reset):
    """« lun 21/12 06:00 ET » depuis le champ reset de Ghost (ISO ou epoch, s ou ms) ; None s'il est illisible."""
    try:
        if isinstance(reset, (int, float)) or (isinstance(reset, str) and reset.strip().isdigit()):
            v = float(reset)
            d = datetime.datetime.fromtimestamp(v / 1000 if v > 1e11 else v, datetime.timezone.utc)
        else:
            d = datetime.datetime.fromisoformat(str(reset).strip().replace("Z", "+00:00"))
            if d.tzinfo is None:
                d = d.replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError):
        return None
    d, zone = (d.astimezone(ET), "ET") if ET else (d.astimezone(datetime.timezone.utc), "UTC")
    return "%s %s %s" % (JOURS[d.weekday()], d.strftime("%d/%m %H:%M"), zone)


def etat_quota(q):
    """Quota Ghost de la semaine épuisé ? Phrase unique, reprise telle quelle par Gatus (garde-glm, ghost-quota-semaine),
    compte_modules.txt et gatus_rouges.txt : un 429 de Ghost se lit « quota épuisé », jamais « panne » (FOCUS, 17/12 16:09)."""
    sem = q.get("semaine") or {}
    pct = sem.get("pct")
    epuise = (pct is not None and pct >= 100) or q.get("code") == 429
    if not epuise:
        return {"epuise": False, "message": ""}
    r = heure_reset(sem.get("reset"))
    return {"epuise": True, "message": "quota Ghost hebdo épuisé (429, reset %s)" % (r or "non donné par Ghost")}


def compter_porte(st, aujourdhui):
    """Lecture incrémentale du journal de la porte : coût du jour au prix du flash, par appelant."""
    if st.get("jour") != aujourdhui:
        st.update(jour=aujourdhui, cout={}, appels={}, jetons={})
    st.setdefault("jetons", {})
    try:
        taille = os.path.getsize(PORTE)
    except Exception:
        st["erreur_journal"] = "journal de la porte illisible"; return st
    off = st.get("offset", 0)
    if off > taille:
        off = 0
    with open(PORTE, "rb") as fh:
        fh.seek(off)
        for l in fh:
            if not l.endswith(b"\n"):
                break
            off += len(l)
            try:
                d = json.loads(l)
            except Exception:
                continue
            if not str(d.get("ts", "")).startswith(aujourdhui) or not str(d.get("fournisseur", "")).startswith("ghost") or not d.get("inference"):
                continue
            tk = d.get("tokens") or {}
            c = (int(tk.get("entree") or 0) * FLASH[0] + int(tk.get("sortie") or 0) * FLASH[1]) / 1e6
            a = d.get("appelant") or "inconnu"
            st["cout"][a] = round(st["cout"].get(a, 0) + c, 6)
            st["appels"][a] = st["appels"].get(a, 0) + 1
            st["jetons"][a] = st["jetons"].get(a, 0) + int(tk.get("entree") or 0) + int(tk.get("sortie") or 0)
    st["offset"] = off
    st.pop("erreur_journal", None)
    return st


def essai(sortie):
    import shutil, tempfile
    d = tempfile.mkdtemp(prefix="essai-garde-")
    jour = datetime.datetime.now().astimezone().strftime("%Y-%m-%d")
    os.makedirs(os.path.join(d, "config")); os.makedirs(os.path.join(d, "porte/logs")); os.makedirs(os.path.join(d, "etat"))
    ecrire(os.path.join(d, "config/budget_glm.json"), {"budget_bascule_jour_usd": 1.0})
    with open(os.path.join(d, "porte/logs/porte.jsonl"), "w") as fh:
        for i in range(2):  # 2 appels de 1,5 M jetons d'entrée et 750 k de sortie = 0,90 $ chacun au prix du flash
            fh.write(json.dumps({"ts": "%sT00:0%d:00-05:00" % (jour, i), "appelant": "bascule_quota", "fournisseur": "ghost",
                                 "inference": True, "tokens": {"entree": 1500000, "sortie": 750000}}) + "\n")
            fh.write(json.dumps({"ts": "%sT00:0%d:30-05:00" % (jour, i), "appelant": "tos_production", "fournisseur": "ghost",
                                 "inference": True, "tokens": {"entree": 1500000, "sortie": 750000}}) + "\n")
    envr = dict(os.environ, GARDE_RACINE=d, GARDE_SANS_GATUS="1", GARDE_PREFIXE="ESSAI (rien à faire) : ",
                GARDE_PLAFOND_JOUR_JETONS="0")  # ce cas prouve la règle en $ seule
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--sans-reseau"], env=envr, capture_output=True, text=True, timeout=60)
    c = lire(os.path.join(d, "etat/garde_glm_coupure.json"))
    st = lire(os.path.join(d, "etat/garde_glm_etat.json"))
    envois = st.get("derniers_envois") or []
    ok_coupe = bool(c.get("coupe"))
    ok_cout = abs(st.get("cout", {}).get("bascule_quota", 0) - 1.8) < 0.01 and abs(st.get("cout", {}).get("tos_production", 0) - 1.8) < 0.01
    ok_ntfy = any(e[1] == "envoyée" for e in envois)
    # 2e passage : la coupure tient, sans renvoyer l'alerte (une seule alerte par coupure et par jour)
    subprocess.run([sys.executable, os.path.abspath(__file__), "--sans-reseau"], env=envr, capture_output=True, text=True, timeout=60)
    st2 = lire(os.path.join(d, "etat/garde_glm_etat.json"))
    ok_une_fois = lire(os.path.join(d, "etat/garde_glm_coupure.json")).get("coupe") and st2.get("derniers_envois") == envois
    lignes = ["Essai synthétique de la garde GLM, %s" % datetime.datetime.now().astimezone().strftime("%d/%m %H:%M:%S %Z"),
              "Plafond du jour 1,00 $ ; deux faux appels bascule_quota de 0,90 $ et deux faux appels tos_production.",
              "%s compte de la porte : bascule_quota %.2f $, tos_production %.2f $ (attendu 1,80 et 1,80)" % (
                  "OK " if ok_cout else "FAUX", st.get("cout", {}).get("bascule_quota", 0), st.get("cout", {}).get("tos_production", 0)),
              "%s coupure nette de bascule_quota : %s" % ("OK " if ok_coupe else "FAUX", "; ".join(c.get("raisons") or ["aucune"])),
              "%s alerte ntfy : %s" % ("OK " if ok_ntfy else "FAUX", "; ".join("%s -> %s" % tuple(e) for e in envois) or "aucune"),
              "%s 2e passage : coupure maintenue, alerte pas renvoyée" % ("OK " if ok_une_fois else "FAUX"),
              "Production (tos_production) jamais coupée par la garde : elle garde la fin de la semaine.",
              "VERDICT : %s" % ("la garde coupe et prévient" if ok_coupe and ok_ntfy and ok_cout and ok_une_fois else "ÉCHEC, voir lignes FAUX"),
              "", "sortie du passage : " + (r.stdout.strip() or r.stderr.strip()[-400:])]
    open(sortie, "w").write("\n".join(lignes) + "\n")
    shutil.rmtree(d, ignore_errors=True)
    print("\n".join(lignes))
    return 0 if ok_coupe and ok_cout and ok_une_fois else 1  # ntfy absent ne casse pas le déploiement, la ligne le dit


def essai_regles(sortie):
    """Règles de coupure du 17/12, sans réseau ni ntfy (HOME jetable) : rejoué à chaque passage d'ansible-pull.
    Chaque cas : un dossier jetable, un faux journal de la porte, une fausse réponse de /v1/usage, verdict attendu."""
    import shutil, tempfile
    jour = datetime.datetime.now().astimezone().strftime("%Y-%m-%d")
    plaf, coup = PLAFOND_JOUR_JETONS or 9200000, int(COUPURE_SEMAINE)  # les valeurs posées par le rôle (unité systemd)

    def cas(nom, jetons_bq, pct_semaine, attendu):
        d = tempfile.mkdtemp(prefix="essai-regles-")
        for s in ("config", "porte/logs", "etat"):
            os.makedirs(os.path.join(d, s))
        ecrire(os.path.join(d, "config/budget_glm.json"), {"budget_bascule_jour_usd": 1000.0})
        with open(os.path.join(d, "porte/logs/porte.jsonl"), "w") as fh:
            for a, n in (("bascule_quota", jetons_bq), ("tos_production", 20000000)):  # la production ne compte jamais
                fh.write(json.dumps({"ts": "%sT00:00:00-05:00" % jour, "appelant": a, "fournisseur": "ghost", "inference": True,
                                     "tokens": {"entree": n * 9 // 10, "sortie": n - n * 9 // 10}}) + "\n")
        u = os.path.join(d, "usage.json")
        ecrire(u, {"week": {"used": pct_semaine * 1250000, "limit": 125000000, "reset": "2026-12-21T11:00:00Z"}})
        envr = dict(os.environ, GARDE_RACINE=d, GARDE_SANS_GATUS="1", HOME=d, GARDE_USAGE_FICHIER=u,
                    GARDE_PLAFOND_JOUR_JETONS=str(plaf), GARDE_COUPURE_SEMAINE_PCT=str(coup))
        subprocess.run([sys.executable, os.path.abspath(__file__)], env=envr, capture_output=True, text=True, timeout=60)
        c = lire(os.path.join(d, "etat/garde_glm_coupure.json"))
        shutil.rmtree(d, ignore_errors=True)
        bon = bool(c.get("coupe")) == attendu and "jour" in c
        return bon, "%s %s : %s (attendu %s) %s" % ("OK  " if bon else "FAUX", nom, "coupé" if c.get("coupe") else "ouvert",
                                                  "coupé" if attendu else "ouvert", "; ".join(c.get("raisons") or []))

    bas = min(30, coup - 1)
    res = [cas("bascule_quota %d jetons aujourd'hui (plafond %d), semaine %d %%" % (plaf + 100000, plaf, bas), plaf + 100000, bas, True),
           cas("bascule_quota %d jetons, semaine %d %% (tos_production 20 M)" % (plaf - 100000, bas), plaf - 100000, bas, False),
           cas("semaine Ghost %d %% (coupure à %d %%), bascule_quota 1 M jetons" % (coup + 1, coup), 1000000, coup + 1, True),
           cas("semaine Ghost %d %%, bascule_quota 1 M jetons" % (coup - 1), 1000000, coup - 1, False)]
    ok = all(b for b, _ in res)
    lignes = ["Essai des règles de coupure de la garde GLM (17/12), %s" % datetime.datetime.now().astimezone().strftime("%d/%m %H:%M:%S %Z"),
              "Plafond du jour %d jetons, coupure à %d %% de la semaine Ghost ; sans réseau, sans ntfy." % (plaf, coup)] + \
             [t for _, t in res] + ["VERDICT : %s" % ("les deux règles coupent bascule_quota, et seulement lui" if ok else "ÉCHEC, voir lignes FAUX")]
    open(sortie, "w").write("\n".join(lignes) + "\n")
    print("\n".join(lignes))
    return 0 if ok else 1


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "essai-regles":
        return essai_regles(sys.argv[sys.argv.index("--sortie") + 1] if "--sortie" in sys.argv else os.path.join(E, "etat/essai_regles_garde.txt"))
    if len(sys.argv) > 1 and sys.argv[1] == "essai":
        return essai(sys.argv[sys.argv.index("--sortie") + 1] if "--sortie" in sys.argv else os.path.join(E, "etat/essai_garde_glm.txt"))
    now = datetime.datetime.now().astimezone()
    jour = now.strftime("%Y-%m-%d")
    st = lire(os.path.join(ETAT, "garde_glm_etat.json"))
    if "--depuis-debut-du-jour" in sys.argv:
        st = {}
    st = compter_porte(st, jour)
    q = {"code": None, "erreur": "sans réseau (banc)"} if "--sans-reseau" in sys.argv else quota_ghost()
    q.update(etat_quota(q))
    ecrire(os.path.join(ETAT, "ghost_quota.json"), q)
    sem = (q.get("semaine") or {}).get("pct")
    b = lire(os.path.join(E, "config/budget_glm.json"))
    plafond = float(b.get("budget_bascule_jour_usd") or 0) or None
    c_bq = st["cout"].get("bascule_quota", 0.0)
    j_bq = st["jetons"].get("bascule_quota", 0)
    raisons = [q["message"]] if q["epuise"] else []
    if plafond and c_bq >= plafond:
        raisons.append("plafond du jour atteint : bascule_quota %.2f $ >= %.2f $ (porte, prix flash)" % (c_bq, plafond))
    if PLAFOND_JOUR_JETONS and j_bq >= PLAFOND_JOUR_JETONS:
        raisons.append("plafond du jour atteint : bascule_quota %d jetons >= %d (porte)" % (j_bq, PLAFOND_JOUR_JETONS))
    if sem is not None and sem >= COUPURE_SEMAINE and not q["epuise"]:
        raisons.append("semaine Ghost à %.0f %% (coupure à %.0f %%) : le reste est gardé pour la production" % (sem, COUPURE_SEMAINE))
    coupure_p = os.path.join(ETAT, "garde_glm_coupure.json")
    avant = lire(coupure_p)
    msgs = []
    if raisons:
        if not (avant.get("coupe") and avant.get("jour") == jour):
            msgs.append(("Garde GLM : bascule coupée", " ; ".join(raisons), "urgent"))
        ecrire(coupure_p, {"coupe": True, "jour": jour, "depuis": avant.get("depuis") if avant.get("coupe") else now.isoformat(timespec="seconds"),
                           "raisons": raisons, "maj": now.isoformat(timespec="seconds")})
    else:
        ecrire(coupure_p, {"coupe": False, "jour": jour, "maj": now.isoformat(timespec="seconds")})
    # alertes de seuil de la semaine Ghost, une fois chacune par semaine (clé : date de reset, sinon numéro de semaine)
    cle_sem = str((q.get("semaine") or {}).get("reset") or now.strftime("%G-S%V"))
    deja = st.setdefault("seuils_envoyes", {}).get(cle_sem, [])
    if sem is not None:
        for s in SEUILS:
            if sem >= s and s not in deja:
                msgs.append(("Ghost : semaine à %.0f %%" % sem, "Allocation Ghost de la semaine utilisée à %.0f %% (seuil %d %%). Reset : %s." % (sem, s, (q.get("semaine") or {}).get("reset") or "?"), "high"))
                deja.append(s)
    st["seuils_envoyes"] = {cle_sem: deja}
    envois = [(t, ntfy(t, m, p)) for t, m, p in msgs]
    st["derniers_envois"] = envois or st.get("derniers_envois", [])
    ecrire(os.path.join(ETAT, "garde_glm_etat.json"), st)
    if q["epuise"]:
        g = gatus("quotas_ghost-quota-semaine", False, q["message"])
    elif sem is not None:
        g = gatus("quotas_ghost-quota-semaine", sem < SEUILS[1], "semaine Ghost %.1f %%" % sem)
    else:
        g = gatus("quotas_ghost-quota-semaine", False, "quota Ghost illisible : code %s %s" % (q.get("code"), (q.get("erreur") or "format inconnu")[:120]))
    g2 = gatus("garde_garde-glm", not raisons, " ; ".join(raisons) or "bascule_quota %.2f $ / %s $, %d / %s jetons" % (c_bq, plafond, j_bq, PLAFOND_JOUR_JETONS))
    print(json.dumps({"semaine_pct": sem, "code_usage": q.get("code"), "cout_jour": st["cout"], "jetons_jour": st["jetons"],
                      "plafond_bascule": plafond, "plafond_jetons": PLAFOND_JOUR_JETONS, "coupure_semaine_pct": COUPURE_SEMAINE,
                      "coupure": bool(raisons), "envois": envois, "gatus": [g, g2]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
