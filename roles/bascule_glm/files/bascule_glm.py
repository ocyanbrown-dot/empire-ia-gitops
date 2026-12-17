#!/usr/bin/env python3
"""Géré par Ansible (empire-ia-gitops, rôle bascule_glm). Ne pas modifier ici : changer le dépôt.

NIVEAU 1 : règles fixes, zéro modèle. Cas d (Ocyan 14/12 23:15) : DRAPEAU de bascule GLM, posé et retiré par CODE.
RÈGLE D'OCYAN (17/12, après l'incident du 15-17/12) : la bascule ne se pose QUE sur une lecture LIVE et DATÉE du quota
Claude. Une lecture périmée, estimée ou illisible = PAS de bascule (avant : « état précédent gardé », ce qui a gardé
tout le travail sur GLM et vidé la semaine Ghost).

Lecture live et datée, dans cet ordre :
  1. mesure directe de moins de DIRECT_MAX_MIN minutes (budget_energie.py, mode « mesure ») ;
  2. refus réel d'Anthropic (cache/claude-quota.json, statut « rejected » écrit par claude-empire sur un 429),
     valable de l'heure où il a été vu jusqu'à son reset, et pas une seconde de plus.
  Une ESTIMATION de budget_energie.py (mode « estimation ») n'est jamais une lecture live.
Décision :
  lecture >= 100 %                      -> drapeau posé, reset_a_la_pose = reset de la lecture ;
  drapeau posé et reset_a_la_pose passé -> retiré (même sans nouvelle mesure : plus d'impasse au reset) ;
  drapeau posé et lecture < 80 %        -> retiré ;
  aucune lecture live                   -> pas de drapeau.
La fiche de bascule_quota (fiches/etat/d10-go-economie-bascule.json) suit : régime « arret » tant que le drapeau tient,
« abonnement » quand il tombe (sinon claude-empire gardait « arret » sans fin, faute de mesure fraîche).
Commandes :
  etat          (minuterie 1 min) écrit etat/bascule_glm.json et son miroir pour la porte
  voie-hermes   affiche « glm » ou « claude » (lu par le rôle hermes_config de GitOps)
  essai         essai à blanc des règles + projection au prochain reset sur les vrais fichiers (code 1 si une règle casse)
  plafond       plafond du cas d (inchangé)
  --pct N       (avec etat) force une lecture directe (bancs)
BASCULE_RACINE / BASCULE_MIROIR / BASCULE_JOURNAL redirigent les écritures (bancs, jamais le vrai drapeau)."""
import datetime, json, os, subprocess, sys, time

E = os.environ.get("BASCULE_RACINE") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIROIR = os.environ.get("BASCULE_MIROIR") or "/var/lib/empire-bascule/bascule_glm.json"
JOURNAL = os.environ.get("BASCULE_JOURNAL") or os.path.join(E, "JOURNAL.md")
SEUIL, DUR, RETOUR, DIRECT_MAX_MIN = 98.0, 100.0, 80.0, 20.0
FICHE_BQ = "fiches/etat/d10-go-economie-bascule.json"


def lire(p, defaut=None):
    try:
        return json.load(open(p))
    except Exception:
        return defaut if defaut is not None else {}


def ecrire(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    t = p + ".tmp%d" % os.getpid()
    json.dump(d, open(t, "w"), ensure_ascii=False, indent=1)
    os.replace(t, p)
    os.chmod(p, 0o644)


def journal(texte):
    try:
        with open(JOURNAL, "a", encoding="utf-8") as f:
            f.write("- %s | bascule-glm | info | %s\n" % (time.strftime("%Y-%m-%d %H:%M"), texte))
    except Exception:
        pass


def dt(s):
    try:
        x = datetime.datetime.fromisoformat(str(s).strip())
        return x if x.tzinfo else x.astimezone()
    except Exception:
        return None


def maintenant():
    return datetime.datetime.now().astimezone()


def mesurer():
    """Sortie de budget_energie.py (sans écriture) : pct, mode (mesure|estimation|attente), mesure_t, reset. None si illisible."""
    try:
        s = subprocess.run([sys.executable, os.path.join(E, "scripts/budget_energie.py"), "--json", "--sans-ecriture"],
                           capture_output=True, text=True, timeout=90).stdout
        d = json.loads(s[s.index("{"):])
        if d.get("pct") is None:
            return {"pct": None, "mode": d.get("mode"), "mesure_t": None, "reset": d.get("reset")}
        return {"pct": float(d["pct"]), "mode": d.get("mode"), "mesure_t": d.get("mesure_t"), "reset": d.get("reset")}
    except Exception:
        return None


def refus_anthropic(now, cache=None):
    """Refus réel de la semaine par Anthropic, valable jusqu'à son reset. None sinon."""
    c = (cache if cache is not None else lire(os.path.join(E, "cache/claude-quota.json"))).get("derniere_fenetre") or {}
    f = (c.get("fenetres") or {}).get("seven_day") or {}
    statut = f.get("statut") or c.get("statut")
    reset, vu = dt(f.get("reset") or c.get("reset")), dt(c.get("vu"))
    if statut == "rejected" and reset and vu and vu <= now < reset:
        return {"pct": 100.0, "mode": "refus", "mesure_t": vu.isoformat(timespec="seconds"),
                "reset": reset.isoformat(timespec="minutes"),
                "source": "refus réel d'Anthropic vu %s, valable jusqu'au reset %s" % (vu.strftime("%d/%m %H:%M"), reset.strftime("%d/%m %H:%M"))}
    return None


def lecture(now, mesure="auto", cache=None):
    """Lecture LIVE et datée du quota Claude, ou None (= pas de bascule)."""
    m = mesurer() if mesure == "auto" else mesure
    if m and m.get("mode") == "mesure" and m.get("pct") is not None:
        t = dt(m.get("mesure_t"))
        if t and 0 <= (now - t).total_seconds() / 60 <= DIRECT_MAX_MIN:
            return dict(m, source="mesure directe de %s" % t.strftime("%d/%m %H:%M"))
    return refus_anthropic(now, cache)


def decider(prec, lec, now):
    """Pur, testé par « essai » : rend (actif, niveau, motif, reset_a_la_pose)."""
    actif = bool(prec.get("actif"))
    r_pose = dt(prec.get("reset_a_la_pose"))
    if lec is None:
        if actif:
            return False, None, "aucune lecture live et datée du quota Claude : bascule retirée, retour sur Claude", None
        return False, None, "aucune lecture live et datée du quota Claude : Claude (jamais de bascule à l'aveugle)", None
    pct, r_lec = lec["pct"], lec.get("reset")
    if actif and r_pose and now >= r_pose:
        return False, None, "reset %s passé : retour sur Claude" % r_pose.strftime("%d/%m %H:%M"), None
    if pct >= DUR:
        return True, "100", "quota %.0f %% (%s) : TOUT sur GLM jusqu'au reset" % (pct, lec.get("source", "?")), \
            (prec.get("reset_a_la_pose") if actif and r_pose else r_lec)
    if actif:
        if pct < RETOUR:
            return False, None, "quota %.0f %% (%s) : retour sur Claude" % (pct, lec.get("source", "?")), None
        return True, "100", "quota %.0f %% < %.0f mais semaine pas remise à zéro : bascule maintenue" % (pct, DUR), \
            (prec.get("reset_a_la_pose") or r_lec)
    if pct >= SEUIL:
        return False, None, "quota %.0f %% >= %.0f : préparation de la passation, Claude travaille jusqu'à %.0f %%" % (pct, SEUIL, DUR), None
    return False, None, "quota %.0f %% : Claude" % pct, None


def coupure_garde(now):
    """Coupure posée par garde_ghost.py (plafond du jour GLM ou 95 % de la semaine Ghost) : rend la raison, sinon None."""
    c = lire(os.path.join(E, "etat/garde_glm_coupure.json"))
    if c.get("coupe") and c.get("jour") == now.strftime("%Y-%m-%d"):
        return "; ".join(c.get("raisons") or ["garde GLM"])
    return None


def appliquer_garde(decision, raison):
    """Pur, testé par « essai » : la garde l'emporte toujours sur la bascule (coupure nette de bascule_quota)."""
    actif, niveau, motif, r_pose = decision
    if raison and actif:
        return False, None, "garde GLM : bascule_quota coupé (%s)" % raison, None
    return decision


def regime_bascule_quota(actif):
    """La fiche de bascule_quota suit le drapeau : « arret » s'il tient, « arret » -> « abonnement » quand il tombe."""
    p = os.path.join(E, FICHE_BQ)
    if not os.path.exists(p):
        return "fiche absente"
    f = lire(p)
    avant = f.get("dernier_regime")
    voulu = "arret" if actif else ("abonnement" if avant == "arret" else avant)
    if voulu == avant:
        return "inchangé (%s)" % avant
    f["dernier_regime"] = voulu
    try:
        ecrire(p, f)
        return "%s -> %s" % (avant, voulu)
    except Exception as e:
        return "écriture impossible : %s" % type(e).__name__


def etat(pct_force=None):
    f = os.path.join(E, "etat/bascule_glm.json"); h = os.path.join(E, "etat/bascule_glm_historique.jsonl")
    prec = lire(f)
    now = maintenant()
    if pct_force is not None:
        lec = {"pct": pct_force, "mode": "mesure", "mesure_t": now.isoformat(timespec="seconds"), "reset": None, "source": "forcée (banc)"}
    else:
        lec = lecture(now)
    actif, niveau, motif, r_pose = appliquer_garde(decider(prec, lec, now), coupure_garde(now))
    d = {"actif": actif, "niveau": niveau, "pct": lec["pct"] if lec else None, "motif": motif,
         "lecture": (lec or {}).get("source", "aucune lecture live et datée"),
         "lecture_t": (lec or {}).get("mesure_t"),
         "maj_epoch": time.time(), "maj": now.strftime("%Y-%m-%dT%H:%M:%S%z"),
         "depuis": prec.get("depuis") if (actif and prec.get("actif")) else (now.strftime("%Y-%m-%dT%H:%M:%S%z") if actif else None),
         "preparation": bool(not actif and lec and lec["pct"] >= SEUIL), "reset_a_la_pose": r_pose,
         "seuil_pct": DUR, "seuil_preparation_pct": SEUIL, "regle": "lecture live et datée seulement (Ocyan 17/12)"}
    d["fiche_bascule_quota"] = regime_bascule_quota(actif)
    ecrire(f, d)
    try:
        ecrire(MIROIR, d)
    except Exception as e:
        d["miroir"] = "écriture impossible : %s" % type(e).__name__
    transition = (bool(prec.get("actif")), prec.get("niveau")) != (actif, niveau)
    if transition:
        ev = "pose" if actif and not prec.get("actif") else ("retire" if prec.get("actif") and not actif else "niveau")
        with open(h, "a") as fh:
            fh.write(json.dumps({"ts": d["maj"], "evenement": ev, "niveau": niveau, "pct": d["pct"], "motif": motif,
                                 "lecture": d["lecture"]}, ensure_ascii=False) + "\n")
        journal("BASCULE GLM %s : %s (drapeau etat/bascule_glm.json, miroir porte)" % (ev.upper(), motif))
    print(json.dumps({k: d[k] for k in ("actif", "niveau", "pct", "motif", "lecture", "reset_a_la_pose")}, ensure_ascii=False))
    return 0


def voie(prec, lec, now, coupure):
    """Pur, testé par « essai » : la voie de Hermes suit la MÊME règle que le drapeau (bascule puis garde).
    17/12 (squelette) : sans la garde, la voie restait « glm » quand la garde coupe Ghost ; la porte refusait alors
    chaque appel de Hermes et le répartiteur kanban les renvoyait toutes les 60 s (3 appels refusés par minute)."""
    return "glm" if appliquer_garde(decider(prec, lec, now), coupure)[0] else "claude"


def voie_hermes():
    now = maintenant()
    print(voie(lire(os.path.join(E, "etat/bascule_glm.json")), lecture(now), now, coupure_garde(now)))
    return 0


def essai(sortie=None):
    """Essai à blanc : règles pures, puis projection sur les vrais fichiers à la minute qui suit le reset."""
    tz = datetime.timezone(datetime.timedelta(hours=-5))
    t = lambda h, m=0, j=17: datetime.datetime(2026, 12, j, h, m, tzinfo=tz)
    refus = {"derniere_fenetre": {"statut": "rejected", "vu": "2026-12-16T02:35:08-05:00",
                                  "fenetres": {"seven_day": {"utilisation": 1, "statut": "rejected", "reset": "2026-12-17T07:00-05:00"}}}}
    ancien = {"actif": True, "niveau": "100", "reset_a_la_pose": None}
    cas = [
        ("drapeau du 15/12 sans reset, refus Anthropic valable, 01:00", ancien, lecture(t(1), None, refus), t(1), True),
        ("même drapeau, 07:01 : le refus a expiré, aucune mesure", ancien, lecture(t(7, 1), None, refus), t(7, 1), False),
        ("drapeau posé reset 07:00, 07:00 pile", {"actif": True, "reset_a_la_pose": "2026-12-17T07:00-05:00"},
         lecture(t(7), None, refus), t(7), False),
        ("estimation à 100 % (pas une mesure), sans drapeau", {"actif": False},
         lecture(t(1), {"pct": 100.0, "mode": "estimation", "mesure_t": t(1).isoformat()}, {}), t(1), False),
        ("estimation à 100 %, drapeau posé", {"actif": True, "reset_a_la_pose": "2026-12-24T07:00-05:00"},
         lecture(t(1), {"pct": 100.0, "mode": "estimation", "mesure_t": t(1).isoformat()}, {}), t(1), False),
        ("mesure directe de 5 min à 100 %, sans drapeau", {"actif": False},
         lecture(t(15), {"pct": 100.0, "mode": "mesure", "mesure_t": t(14, 55).isoformat(), "reset": "2026-12-24T07:00-05:00"}, {}), t(15), True),
        ("mesure directe de 40 min à 100 % (périmée)", {"actif": False},
         lecture(t(15), {"pct": 100.0, "mode": "mesure", "mesure_t": t(14, 20).isoformat()}, {}), t(15), False),
        ("drapeau posé, mesure directe fraîche à 50 %", {"actif": True, "reset_a_la_pose": "2026-12-24T07:00-05:00"},
         lecture(t(15), {"pct": 50.0, "mode": "mesure", "mesure_t": t(14, 58).isoformat()}, {}), t(15), False),
        ("drapeau posé, mesure directe fraîche à 90 %, semaine pas remise", {"actif": True, "reset_a_la_pose": "2026-12-24T07:00-05:00"},
         lecture(t(15), {"pct": 90.0, "mode": "mesure", "mesure_t": t(14, 58).isoformat()}, {}), t(15), True),
        ("illisible (budget_energie muet), drapeau posé", {"actif": True}, lecture(t(3), None, {}), t(3), False),
    ]
    L, ok = ["ESSAI À BLANC DE LA BASCULE GLM (%s)" % maintenant().strftime("%Y-%m-%d %H:%M %Z")], True
    for nom, prec, lec, now, attendu in cas:
        a = decider(prec, lec, now)[0]
        ok &= a == attendu
        L.append("%s %s : %s (attendu %s)" % ("OK  " if a == attendu else "FAUX", nom, "GLM" if a else "Claude", "GLM" if attendu else "Claude"))
    g = appliquer_garde((True, "100", "refus réel", None), "plafond du jour atteint (essai)")[0]
    ok &= g is False
    plein = lecture(t(15), {"pct": 100.0, "mode": "mesure", "mesure_t": t(14, 58).isoformat()}, {})
    for nom, coupure, attendu in [("quota Claude à 100 %, Ghost ouvert", None, "glm"),
                                  ("quota Claude à 100 %, garde a coupé Ghost", "plafond du jour atteint (essai)", "claude")]:
        v = voie({"actif": False}, plein, t(15), coupure)
        ok &= v == attendu
        L.append("%s voie de Hermes, %s : %s (attendu %s)" % ("OK  " if v == attendu else "FAUX", nom, v, attendu))
    L.append("%s garde GLM au plafond alors que la bascule tient : %s (attendu Claude, bascule_quota coupé)" % ("OK  " if not g else "FAUX", "GLM" if g else "Claude"))
    # projection réelle : le drapeau et le cache tels qu'ils sont, une minute après le reset annoncé
    prec = lire(os.path.join(E, "etat/bascule_glm.json"))
    r = refus_anthropic(maintenant())
    reset = dt((r or {}).get("reset") or prec.get("reset_a_la_pose"))
    if reset is None:
        L.append("PROJECTION : aucun refus Anthropic en cours ni reset noté : la bascule est déjà levée ou le sera à la prochaine minute")
        proj = decider(prec, None, maintenant())[0]
        ok &= not proj
    else:
        apres = reset + datetime.timedelta(minutes=1)
        proj = decider(prec, lecture(apres, None), apres)[0]
        ok &= not proj
        L.append("PROJECTION RÉELLE à %s (reset + 1 min, sans aucune nouvelle mesure) : %s" % (apres.strftime("%d/%m %H:%M %Z"), "GLM (FAUX)" if proj else "Claude"))
    now = maintenant()
    L.append("MAINTENANT : %s (lecture : %s)" % ("GLM" if decider(prec, lecture(now), now)[0] else "Claude",
                                                (lecture(now) or {}).get("source", "aucune lecture live et datée")))
    L.append("VERDICT : %s" % ("toutes les règles tiennent" if ok else "UNE RÈGLE CASSE"))
    texte = "\n".join(L) + "\n"
    if sortie:
        os.makedirs(os.path.dirname(sortie), exist_ok=True)
        open(sortie, "w", encoding="utf-8").write(texte)
    print(texte, end="")
    return 0 if ok else 1


def plafond():
    sys.path.insert(0, os.path.join(E, "scripts"))
    import bascule_quota as BQ
    tot, n = 0.0, 0
    lim = time.time() - 7 * 86400
    for l in open(os.path.join(E, "logs/claude.jsonl"), errors="replace"):
        try:
            r = json.loads(l)
            t = time.mktime(time.strptime(r["ts"][:19], "%Y-%m-%dT%H:%M:%S"))
        except Exception:
            continue
        if t < lim or r.get("voie") == "glm":
            continue
        args = ["--model", str(r.get("model") or ""), str(r.get("tache") or "")]
        if BQ.basculable(args) and not any(x in str(r.get("tache") or "").lower() for x in BQ.PRODUCTION):
            tot += float(r.get("cout_usd") or 0); n += 1
    jour = round(tot / 7, 4)
    p = os.path.join(E, "config/budget_glm.json"); b = lire(p)
    b["budget_bascule_jour_usd"] = jour
    b["budget_bascule_mesure"] = {"appels_7j": n, "cout_7j_usd": round(tot, 2), "source": "logs/claude.jsonl (non essentiels = basculables et hors production)", "maj": time.strftime("%Y-%m-%dT%H:%M:%S")}
    ecrire(p, b)
    print("plafond d = %.4f $/jour (%d appels, %.2f $ sur 7 j)" % (jour, n, tot)); return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "plafond": sys.exit(plafond())
    if a and a[0] == "voie-hermes": sys.exit(voie_hermes())
    if a and a[0] == "essai": sys.exit(essai(a[a.index("--sortie") + 1] if "--sortie" in a else None))
    if a and a[0] == "etat":
        pf = float(a[a.index("--pct") + 1]) if "--pct" in a else None
        sys.exit(etat(pf))
    print(__doc__); sys.exit(2)
