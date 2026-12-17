#!/usr/bin/env python3
"""Géré par Ansible (empire-ia-gitops, rôle bascule_glm). Lancé chaque minute (empire-garde-ghost.timer).

1. QUOTA GHOST EN DIRECT : GET 127.0.0.1:5799/ghost/v1/usage par la porte (appelant « sonde », lecture sans inférence).
   Écrit etat/ghost_quota.json, pointe la sonde Gatus « ghost-quota-semaine » (rouge à 95 % ou illisible) et envoie
   une alerte ntfy sur l'iPhone d'Ocyan au premier passage de 80 % puis de 95 % de la semaine (une fois par seuil et
   par semaine).
2. GARDE GLM : compte les MÊMES appels que le journal de la porte (porte/logs/porte.jsonl, lecture incrémentale),
   coût au vrai prix du flash. Avant : garde_glm.py vivait dans LiteLLM, arrêté le 16/12, et ne comptait plus rien.
   Au plafond du jour (config/budget_glm.json : budget_bascule_jour_usd) OU à 95 % de la semaine Ghost : coupure nette
   de l'appelant bascule_quota (fichier etat/garde_glm_coupure.json, lu par bascule_glm.py, qui retire le drapeau ;
   la porte refuse alors bascule_quota) + alerte ntfy immédiate. Les appelants de production (tos_production...)
   ne sont jamais coupés par la garde : la fin de la semaine leur reste.
3. QUOTA ÉPUISÉ ≠ PANNE (ADR 0010) : quand Ghost refuse en 429 (lu sur /v1/usage ou dans le journal de la porte depuis
   moins de 15 min) ou que la semaine est à 100 %, les sondes garde-glm et ghost-quota-semaine portent le message
   « quota Ghost hebdo épuisé (429, reset lun 21/12 06:00 ET) », calculé à chaque passage (code lu, reset lu à l'heure
   de l'Est). Écrit aussi dans etat/ghost_quota.json (« epuise », « message ») : compte_modules.py le reprend comme
   cause des sondes GLM rouges (transaction-glm, repli-quota-glm) au lieu de « condition fausse ».
Usage : garde_ghost.py            passage normal (minuterie d'une minute)
        garde_ghost.py tester     essai sans réseau du message de quota épuisé ; imprime GARDE_MSG_OK
        garde_ghost.py essai --sortie F   essai synthétique : dossier jetable, plafond 1 $, deux faux appels
                                          bascule_quota à 0,90 $ -> la garde doit couper et envoyer UNE vraie alerte ntfy
                                          marquée ESSAI ; écrit le verdict dans F, code 1 si la garde n'a pas coupé."""
import datetime, json, os, subprocess, sys, time, urllib.request

E = os.environ.get("GARDE_RACINE") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREFIXE = os.environ.get("GARDE_PREFIXE", "")
ETAT = os.path.join(E, "etat")
PORTE = os.environ.get("GARDE_PORTE_JOURNAL") or os.path.join(E, "porte/logs/porte.jsonl")
NTFY_ENV = os.path.expanduser("~/.config/empire/ntfy.env")
POINTEUR = os.path.expanduser("~/.config/empire/gatus_pointer.sh")
FLASH = (0.2, 0.8)
SEUILS = (80, 95)
JOURS = ("lun", "mar", "mer", "jeu", "ven", "sam", "dim")
FRAIS_429 = 900  # un refus 429 de Ghost lu dans le journal compte 15 min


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
    rq = urllib.request.Request("http://127.0.0.1:5799/ghost/v1/usage", headers={"X-Porte-Appelant": "sonde"})
    t = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    try:
        r = urllib.request.urlopen(rq, timeout=20)
        brut = json.loads(r.read())
        code = r.status
    except urllib.error.HTTPError as x:
        corps = x.read()[:300].decode("utf-8", "replace")
        reset = next((x.headers.get(h) for h in ("X-RateLimit-Reset", "RateLimit-Reset", "Retry-After") if x.headers.get(h)), None)
        try:
            j = json.loads(corps)
            reset = next((j[k] for k in ("resets_at", "reset_at", "reset", "period_end") if isinstance(j, dict) and j.get(k)), reset)
        except ValueError:
            pass
        return {"maj": t, "code": x.code, "erreur": corps, "reset_429": reset}
    except Exception as x:
        return {"maj": t, "code": None, "erreur": "%s : %s" % (type(x).__name__, str(x)[:200])}
    f = fenetres(brut)
    sem = next((x for x in f if any(m in x["fenetre"].lower() for m in ("week", "semaine", "7d", "seven"))), None)
    return {"maj": t, "code": code, "semaine": sem, "fenetres": f, "cles": sorted(brut.keys()) if isinstance(brut, dict) else None,
            "plan": brut.get("plan") if isinstance(brut, dict) else None}


def compter_porte(st, aujourdhui):
    """Lecture incrémentale du journal de la porte : coût du jour au prix du flash, par appelant."""
    if st.get("jour") != aujourdhui:
        st.update(jour=aujourdhui, cout={}, appels={})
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
            code = d.get("code") or d.get("statut") or d.get("status")
            if str(d.get("fournisseur", "")).startswith("ghost") and str(code) == "429":
                st["dernier_429"] = {"ts": d.get("ts"), "reset": d.get("reset") or d.get("retry_after"),
                                     "texte": str(d.get("erreur") or d.get("error") or "")[:200]}
            if not str(d.get("ts", "")).startswith(aujourdhui) or not str(d.get("fournisseur", "")).startswith("ghost") or not d.get("inference"):
                continue
            tk = d.get("tokens") or {}
            c = (int(tk.get("entree") or 0) * FLASH[0] + int(tk.get("sortie") or 0) * FLASH[1]) / 1e6
            a = d.get("appelant") or "inconnu"
            st["cout"][a] = round(st["cout"].get(a, 0) + c, 6)
            st["appels"][a] = st["appels"].get(a, 0) + 1
    st["offset"] = off
    st.pop("erreur_journal", None)
    return st


def heure_et(v, now):
    """Date de reset lisible à l'heure de l'Est (« lun 21/12 06:00 ET »), lue depuis une date ISO (sans fuseau = UTC),
    un horodatage epoch (s ou ms) ou un nombre de secondes restantes (Retry-After). Illisible : la valeur brute."""
    if v in (None, ""):
        return None
    from zoneinfo import ZoneInfo
    try:
        f = float(v)
        f = f / 1000.0 if f > 1e12 else f
        d = now + datetime.timedelta(seconds=f) if f < 1e8 else datetime.datetime.fromtimestamp(f, datetime.timezone.utc)
    except (TypeError, ValueError):
        try:
            d = datetime.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        except ValueError:
            return str(v)[:40]
        d = d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)
    d = d.astimezone(ZoneInfo("America/New_York"))
    return "%s %s ET" % (JOURS[d.weekday()], d.strftime("%d/%m %H:%M"))


def epuisement(q, st, now):
    """(hebdo, message) quand Ghost refuse : 429 lu sur /v1/usage ou dans le journal (< 15 min), ou semaine à 100 %.
    Un 429 n'est dit « hebdo » que si la semaine lue est à 95 % ou plus ou si le refus le dit ; sinon il est dit tel quel."""
    sem = q.get("semaine") or {}
    pct = sem.get("pct")
    r429 = None
    if q.get("code") == 429:
        r429 = {"reset": q.get("reset_429"), "texte": q.get("erreur") or ""}
    else:
        d = st.get("dernier_429") or {}
        try:
            if (now - datetime.datetime.fromisoformat(str(d.get("ts")))).total_seconds() < FRAIS_429:
                r429 = d
        except (TypeError, ValueError):
            pass
    if r429 is None and (pct is None or pct < 100):
        return False, None
    texte = str((r429 or {}).get("texte") or "").lower()
    hebdo = (pct is not None and pct >= 100) or (r429 is not None and (
        (pct is not None and pct >= SEUILS[1]) or any(m in texte for m in ("week", "hebdo", "semaine", "7d", "7-day"))))
    reset = heure_et(sem.get("reset") or (r429 or {}).get("reset"), now)
    reset = "reset " + reset if reset else "reset non lu"
    preuve = "429" if r429 is not None else "%.0f %%" % pct
    if hebdo:
        return True, "quota Ghost hebdo épuisé (%s, %s)" % (preuve, reset)
    return False, "Ghost refuse (429, %s ; semaine lue : %s)" % (reset, "%.0f %%" % pct if pct is not None else "illisible")


def tester():
    """Essai sans réseau du message de quota épuisé (appelé par le rôle à chaque passage)."""
    now = datetime.datetime(2026, 12, 17, 20, 0, tzinfo=datetime.timezone.utc)
    lundi = "2026-12-21T11:00:00Z"
    cas = [
        ("usage 429 + semaine 100 %", {"code": 429, "reset_429": None, "semaine": {"pct": 100.0, "reset": lundi}}, {},
         (True, "quota Ghost hebdo épuisé (429, reset lun 21/12 06:00 ET)")),
        ("429 du journal récent, semaine 97 %", {"code": 200, "semaine": {"pct": 97.0, "reset": lundi}},
         {"dernier_429": {"ts": "2026-12-17T14:55:00-05:00", "reset": None, "texte": "rate limited"}},
         (True, "quota Ghost hebdo épuisé (429, reset lun 21/12 06:00 ET)")),
        ("429 du journal vieux de 2 h", {"code": 200, "semaine": {"pct": 97.0, "reset": lundi}},
         {"dernier_429": {"ts": "2026-12-17T13:00:00-05:00"}}, (False, None)),
        ("usage 429, semaine illisible, refus qui dit weekly, reset epoch", {"code": 429, "erreur": "Weekly quota exceeded",
                                                                          "reset_429": "1797850800"}, {},
         (True, "quota Ghost hebdo épuisé (429, reset lun 21/12 06:00 ET)")),
        ("429 sans indice de semaine", {"code": 429, "erreur": "too many requests", "reset_429": "60"}, {},
         (False, "Ghost refuse (429, reset jeu 17/12 15:01 ET ; semaine lue : illisible)")),
        ("semaine 100 % sans 429", {"code": 200, "semaine": {"pct": 100.0, "reset": None}}, {},
         (True, "quota Ghost hebdo épuisé (100 %, reset non lu)")),
        ("semaine 50 %", {"code": 200, "semaine": {"pct": 50.0, "reset": lundi}}, {}, (False, None)),
    ]
    ko = ["%s : %r" % (nom, epuisement(q, st, now)) for nom, q, st, attendu in cas if epuisement(q, st, now) != attendu]
    print("GARDE_MSG_OK" if not ko else "GARDE_MSG_KO " + " | ".join(ko))
    return 0 if not ko else 3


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
    envr = dict(os.environ, GARDE_RACINE=d, GARDE_SANS_GATUS="1", GARDE_PREFIXE="ESSAI (rien à faire) : ")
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


def main():
    if sys.argv[1:] == ["tester"]:
        return tester()
    if len(sys.argv) > 1 and sys.argv[1] == "essai":
        return essai(sys.argv[sys.argv.index("--sortie") + 1] if "--sortie" in sys.argv else os.path.join(E, "etat/essai_garde_glm.txt"))
    now = datetime.datetime.now().astimezone()
    jour = now.strftime("%Y-%m-%d")
    st = lire(os.path.join(ETAT, "garde_glm_etat.json"))
    if "--depuis-debut-du-jour" in sys.argv:
        st = {}
    st = compter_porte(st, jour)
    q = {"code": None, "erreur": "sans réseau (banc)"} if "--sans-reseau" in sys.argv else quota_ghost()
    hebdo, msg_q = epuisement(q, st, now)
    q.update(epuise=hebdo, message=msg_q)
    ecrire(os.path.join(ETAT, "ghost_quota.json"), q)
    sem = (q.get("semaine") or {}).get("pct")
    b = lire(os.path.join(E, "config/budget_glm.json"))
    plafond = float(b.get("budget_bascule_jour_usd") or 0) or None
    c_bq = st["cout"].get("bascule_quota", 0.0)
    raisons = []
    if plafond and c_bq >= plafond:
        raisons.append("plafond du jour atteint : bascule_quota %.2f $ >= %.2f $ (porte, prix flash)" % (c_bq, plafond))
    if hebdo:
        raisons.insert(0, msg_q)  # quota vide : la cause dite en premier, ce n'est pas une panne de la passerelle
    elif sem is not None and sem >= SEUILS[1]:
        raisons.append("semaine Ghost à %.0f %% : le reste est gardé pour la production" % sem)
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
    if msg_q:
        g = gatus("quotas_ghost-quota-semaine", False, msg_q)
    elif sem is not None:
        g = gatus("quotas_ghost-quota-semaine", sem < SEUILS[1], "semaine Ghost %.1f %%" % sem)
    else:
        g = gatus("quotas_ghost-quota-semaine", False, "quota Ghost illisible : code %s %s" % (q.get("code"), (q.get("erreur") or "format inconnu")[:120]))
    g2 = gatus("garde_garde-glm", not raisons, " ; ".join(raisons) or "bascule_quota %.2f $ / %s $" % (c_bq, plafond))
    print(json.dumps({"semaine_pct": sem, "code_usage": q.get("code"), "quota": msg_q, "cout_jour": st["cout"], "plafond_bascule": plafond,
                      "coupure": bool(raisons), "envois": envois, "gatus": [g, g2]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
