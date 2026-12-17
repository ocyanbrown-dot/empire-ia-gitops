#!/usr/bin/env python3
"""juge_fiabilite.py : mesure si le juge (scripts/juge_reel.py) est d'accord avec Ocyan ET avec les vues. Condition pour publier aux
abonnes sans le oui d'Ocyan (decision 12/12 20:00).

NIVEAU 1 : regles fixes, zero modele, stdlib seulement. Chaque sortie = VERT/ROUGE/PANNE type avec l'action suivante ; jamais de verdict
invente : sans donnees suffisantes c'est ROUGE honnete avec n_verdicts, n_trials et ce qui manque.

DONNEES LUES (lecture seule) :
  - Verdicts d'Ocyan, source 1 : etat/approbations.jsonl. Une ligne {"n","reponse":"OUI|NON"} sans "par":"hermes" (ecrite par
    canal-ocyan/reponses.py) se rattache au Reel de la ligne {"type":"reel","n","fichier"} de meme n. Par Reel, la DERNIERE reponse compte.
  - Verdicts d'Ocyan, source 2 (GitOps 17/12, cause du compteur a 0) : etat/verdict_ocyan.json, liste "motifs". Quand Ocyan dit NON
    dans la conversation (et pas par WhatsApp), c'est Hermes qui retire le Reel et l'ecrit avec "par":"hermes" dans approbations.jsonl,
    ligne volontairement ecartee ci-dessus. La meme parole est gardee dans verdict_ocyan.json avec la source
    « retire_par_hermes (parole d'Ocyan) » : seules ces lignes-la comptent (NON d'Ocyan = A_REFAIRE). Un retrait d'Hermes sans
    « parole d'Ocyan » n'est jamais un verdict d'Ocyan. Une reponse OUI/NON ecrite plus tard dans approbations.jsonl l'emporte.
  OUI = PUBLIABLE, NON = A_REFAIRE.
  - Verdicts du juge : etat/juge/journal.jsonl (reel, verdict). Par Reel, on prend le dernier verdict rendu A L'AVEUGLE (aveugle=true) ;
    a defaut le dernier verdict tout court. Un Reel jamais juge n'est pas compare (compte dans n_sans_verdict_juge, jamais « d'accord »).
  - Trials publies : etat/trials_publies.jsonl, une ligne {"compte","fichier","permalink"|"url"} par Reel publie en Trial (a ecrire par
    publier_reels_jour.py --trial ; ABSENT a ce jour -> n_trials = 0 -> ROUGE honnete). Vues : etat/insights_gagnants.json (Graph API,
    insights_gagnants.py). Un Trial n'est compte que s'il a >= 72 h et des vues lisibles. Mediane du compte sur 30 jours = medias du compte
    publies depuis <= 30 jours avec vues lisibles (au moins 5, sinon « mediane inconnue » : pas de comparaison, jamais de VERT).
SEUILS (du contrat de preuve_juge_fiable.sh, jamais baisses) : accord_ocyan >= 0.9 sur >= 10 verdicts d'Ocyan compares ;
  Trials : mediane des vues des Reels juges PUBLIABLE >= mediane du compte sur 30 jours. Minimum de Trials matures pose ici : 5.

SORTIE : etat/juge_fiabilite.json {statut, accord_ocyan, n_verdicts, n_accords, desaccords[], n_ocyan_par_source{}, trials_ok, n_trials,
  n_trials_publiables, trials_par_compte{}, raisons[], action, genere} + historique etat/juge_fiabilite.jsonl (boucle d'apprentissage).
CODES : 0 VERT | 1 ROUGE (pas encore prouve fiable, ecrit quand meme) | 2 PANNE (donnee illisible / ecriture impossible) | 3 usage.
Usage : juge_fiabilite.py [--a-sec] [--json] | --tester (fixtures synthetiques -> FIABILITE_OK, n'ecrit pas le vrai etat)
Declencheur : timer --user juge-fiabilite (quotidien 08:30) ; preuve : bash ~/empire-ia/preuves/noyau/preuve_juge_fiable.sh
Gere par GitOps (role production_juge du depot empire-ia-gitops) depuis le 17/12.
"""
import datetime, json, os, re, sys, tempfile
from statistics import median

E = os.environ.get("JUGE_FIAB_RACINE") or os.path.expanduser("~/empire-ia")
SEUIL_ACCORD, MIN_VERDICTS, MIN_TRIALS, MIN_MEDIAS_30J, AGE_MIN_H = 0.9, 10, 5, 5, 72
PAROLE_OCYAN = "parole d'ocyan"


class Panne(Exception):
    pass


def chemins(racine):
    return dict(appro=f"{racine}/etat/approbations.jsonl", juge=f"{racine}/etat/juge/journal.jsonl",
                verdict=f"{racine}/etat/verdict_ocyan.json", paroles=f"{racine}/etat/paroles_ocyan.json",
                trials=f"{racine}/etat/trials_publies.jsonl", insights=f"{racine}/etat/insights_gagnants.json",
                sortie=f"{racine}/etat/juge_fiabilite.json", hist=f"{racine}/etat/juge_fiabilite.jsonl")


def lire_jsonl(p, obligatoire):
    if not os.path.exists(p):
        if obligatoire:
            raise Panne(f"{p} absent. Action : verifier que la piece qui l'ecrit tourne.")
        return []
    out = []
    try:
        for i, l in enumerate(open(p, encoding="utf-8"), 1):
            if l.strip():
                try:
                    out.append(json.loads(l))
                except ValueError:
                    raise Panne(f"{p}:{i} JSON illisible. Action : corriger ou ecarter cette ligne puis relancer.")
    except OSError as e:
        raise Panne(f"{p} illisible ({e})")
    return out


def lire_motifs(p):
    """-> liste des motifs de etat/verdict_ocyan.json ([] si le fichier n'existe pas)."""
    if not os.path.exists(p):
        return []
    try:
        d = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Panne(f"{p} illisible ({e}). Action : relancer la piece qui ecrit verdict_ocyan.json.")
    m = d.get("motifs") if isinstance(d, dict) else None
    return m if isinstance(m, list) else []


def base(f):
    return re.sub(r"\.mp4$", "", os.path.basename(f or ""))


def verdicts_ocyan(lignes, motifs=()):
    """-> ({reel: 'PUBLIABLE'|'A_REFAIRE'}, {source: nombre}).
    D'abord les NON d'Ocyan dits dans la conversation (motifs « parole d'Ocyan »), puis ses reponses OUI/NON du canal,
    qui l'emportent pour un meme Reel. Jamais un retrait d'Hermes sans parole d'Ocyan."""
    out, source = {}, {}
    for m in motifs:
        if not isinstance(m, dict) or PAROLE_OCYAN not in str(m.get("source", "")).lower():
            continue
        r = base(m.get("fichier"))
        if r:
            out[r] = "A_REFAIRE"
            source[r] = ("conversation (gardée par GitOps)" if m.get("par") == "gitops"
                         else "conversation (retire par Hermes sur parole d'Ocyan)")
    reel_de_n = {}
    for d in lignes:
        if d.get("type") == "reel":
            f = d.get("fichier") or d.get("fichier_echec")
            if f and d.get("n") is not None:
                reel_de_n[d["n"]] = base(f)
    for d in lignes:  # ordre du fichier = ordre chronologique
        rep = str(d.get("reponse") or "").strip().upper()
        if d.get("par") == "hermes" or rep not in ("OUI", "NON") or d.get("n") not in reel_de_n:
            continue
        out[reel_de_n[d["n"]]] = "PUBLIABLE" if rep == "OUI" else "A_REFAIRE"
        source[reel_de_n[d["n"]]] = "canal (reponse OUI/NON)"
    compte = {}
    for s in source.values():
        compte[s] = compte.get(s, 0) + 1
    return out, compte


def verdicts_juge(lignes):
    """-> {reel: verdict} : dernier verdict a l'aveugle, sinon dernier verdict."""
    aveugle, tout = {}, {}
    for d in lignes:
        r, v = d.get("reel"), d.get("verdict")
        if not r or v not in ("PUBLIABLE", "A_REFAIRE"):
            continue
        tout[base(r)] = v
        if d.get("aveugle"):
            aveugle[base(r)] = v
    return {**tout, **aveugle}


def accord(ocyan, juge):
    comp = [(r, o, juge[r]) for r, o in sorted(ocyan.items()) if r in juge]
    ok = sum(1 for _, o, j in comp if o == j)
    return dict(n_verdicts=len(comp), n_accords=ok, accord_ocyan=round(ok / len(comp), 4) if comp else 0.0,
                n_ocyan=len(ocyan), n_sans_verdict_juge=sum(1 for r in ocyan if r not in juge),
                desaccords=[{"reel": r, "ocyan": o, "juge": j} for r, o, j in comp if o != j])


def mesure_trials(trials, insights, juge, maintenant):
    """-> dict. Compare les vues des Trials juges PUBLIABLE a la mediane 30 j du compte."""
    par_url = {}
    for c in (insights or {}).get("comptes", []):
        for m in c.get("medias", []):
            if m.get("permalink"):
                par_url[m["permalink"].rstrip("/")] = (c.get("handle"), m)
    par_compte, medianes = {}, {}
    n_mature = n_publiables = 0
    for c in (insights or {}).get("comptes", []):
        v30 = []
        for m in c.get("medias", []):
            try:
                age_h = (maintenant - datetime.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z")).total_seconds() / 3600
            except (KeyError, ValueError):
                continue
            if age_h <= 30 * 24 and isinstance(m.get("vues"), (int, float)):
                v30.append(m["vues"])
        medianes[c.get("handle")] = (median(v30), len(v30)) if len(v30) >= MIN_MEDIAS_30J else (None, len(v30))
    for t in trials:
        url = (t.get("permalink") or t.get("url") or "").rstrip("/")
        hit = par_url.get(url)
        if not hit:
            continue
        handle, m = hit
        try:
            age_h = (maintenant - datetime.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z")).total_seconds() / 3600
        except (KeyError, ValueError):
            continue
        if age_h < AGE_MIN_H or not isinstance(m.get("vues"), (int, float)):
            continue
        n_mature += 1
        if juge.get(base(t.get("fichier"))) == "PUBLIABLE":
            n_publiables += 1
            par_compte.setdefault(handle, []).append(m["vues"])
    detail, tous_ok = {}, bool(par_compte)
    for h, vues in par_compte.items():
        med_c, n30 = medianes.get(h, (None, 0))
        ok = med_c is not None and median(vues) >= med_c
        detail[h] = dict(n=len(vues), mediane_trials=median(vues), mediane_compte_30j=med_c, n_medias_30j=n30, ok=ok)
        tous_ok = tous_ok and ok
    return dict(n_trials=len(trials), n_trials_matures=n_mature, n_trials_publiables=n_publiables, trials_par_compte=detail,
                trials_ok=bool(tous_ok and n_publiables >= MIN_TRIALS))


def evaluer(racine, maintenant):
    p = chemins(racine)
    ocy, par_source = verdicts_ocyan(lire_jsonl(p["appro"], True), lire_motifs(p["verdict"]) + lire_motifs(p["paroles"]))
    jug = verdicts_juge(lire_jsonl(p["juge"], True))
    trials = lire_jsonl(p["trials"], False)
    try:
        ins = json.load(open(p["insights"])) if os.path.exists(p["insights"]) else None
    except (OSError, ValueError) as e:
        raise Panne(f"{p['insights']} illisible ({e}). Action : relancer insights_gagnants.py.")
    a = accord(ocy, jug)
    t = mesure_trials(trials, ins, jug, maintenant)
    raisons = []
    if a["n_verdicts"] < MIN_VERDICTS:
        raisons.append(f"seulement {a['n_verdicts']} verdict(s) d'Ocyan compare(s) au juge (il en faut {MIN_VERDICTS}) : "
                       f"{a['n_ocyan']} verdict(s) d'Ocyan lus, {a['n_sans_verdict_juge']} sans verdict du juge")
    elif a["accord_ocyan"] < SEUIL_ACCORD:
        raisons.append(f"accord avec Ocyan {a['accord_ocyan']} < {SEUIL_ACCORD} ({len(a['desaccords'])} desaccord(s))")
    if ins is None:
        raisons.append("etat/insights_gagnants.json absent : relancer insights_gagnants.py")
    if not trials:
        raisons.append("aucun Trial enregistre (etat/trials_publies.jsonl absent ou vide) : publier_reels_jour.py --trial doit y ecrire chaque Trial")
    elif t["n_trials_publiables"] < MIN_TRIALS:
        raisons.append(f"{t['n_trials_publiables']} Trial(s) PUBLIABLE mature(s) avec vues lisibles (il en faut {MIN_TRIALS}) sur {t['n_trials']} enregistre(s)")
    elif not t["trials_ok"]:
        raisons.append("la mediane des vues des Trials juges PUBLIABLE est sous la mediane du compte sur 30 jours (ou celle-ci est inconnue)")
    vert = a["n_verdicts"] >= MIN_VERDICTS and a["accord_ocyan"] >= SEUIL_ACCORD and t["trials_ok"]
    return {"statut": "VERT" if vert else "ROUGE", **a, "n_ocyan_par_source": par_source, **t, "raisons": raisons,
            "action": ("rien : publication aux abonnes permise" if vert else
                       "attendre / produire les donnees manquantes ; tant que ROUGE, Reels aux abonnes = oui d'Ocyan"),
            "seuils": dict(accord=SEUIL_ACCORD, min_verdicts=MIN_VERDICTS, min_trials=MIN_TRIALS),
            "genere": maintenant.astimezone().isoformat(timespec="seconds")}


def ecrire(res, p):
    try:
        os.makedirs(os.path.dirname(p["sortie"]), exist_ok=True)
        tmp = p["sortie"] + ".tmp"
        json.dump(res, open(tmp, "w"), ensure_ascii=False, indent=1)
        os.replace(tmp, p["sortie"])
        with open(p["hist"], "a", encoding="utf-8") as f:
            f.write(json.dumps({k: res[k] for k in ("genere", "statut", "accord_ocyan", "n_verdicts", "n_trials_publiables", "trials_ok")}) + "\n")
    except OSError as e:
        raise Panne(f"ecriture impossible ({e})")


def tester():
    """Fixtures synthetiques dans un dossier temporaire ; le vrai etat n'est jamais touche."""
    now = datetime.datetime(2026, 12, 12, tzinfo=datetime.timezone.utc)
    def jl(path, rows):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w").write("".join(json.dumps(r) + "\n" for r in rows))
    def monter(accords, desaccords, trial_vues, med_compte, par_conversation=0, retrait_sans_parole=0):
        d = tempfile.mkdtemp(prefix="juge_fiab_")
        p = chemins(d)
        appro, jug, n, motifs = [], [], 0, []
        for i in range(accords + desaccords):
            n += 1; r = f"alwaysgraceblair_2026-12-{i + 1:02d}_REEL_1"
            appro += [{"type": "reel", "fichier": f"/x/{r}.mp4", "n": n, "reponse": None},
                      {"n": n, "reponse": "OUI" if i % 2 else "NON"}]
            v = ("PUBLIABLE" if i % 2 else "A_REFAIRE") if i < accords else ("A_REFAIRE" if i % 2 else "PUBLIABLE")
            jug.append({"reel": r, "verdict": v, "aveugle": True})
        for i in range(par_conversation):   # NON d'Ocyan dits en conversation, retires par Hermes
            n += 1; r = f"nicoleandjacques_2026-12-{i + 1:02d}_REEL_3"
            appro += [{"type": "reel", "fichier": f"/x/{r}.mp4", "n": n, "reponse": None},
                      {"n": n, "reponse": "retire par Hermes : rejete par Ocyan", "par": "hermes"}]
            motifs.append({"fichier": r + ".mp4", "source": "retire_par_hermes (parole d'Ocyan)"})
            jug.append({"reel": r, "verdict": "A_REFAIRE", "aveugle": True})
        for i in range(retrait_sans_parole):   # retrait d'Hermes sans parole d'Ocyan : jamais un verdict
            r = f"wowproductsclub_2026-12-{i + 1:02d}_REEL_2"
            motifs.append({"fichier": r + ".mp4", "source": "retire_par_hermes"})
            jug.append({"reel": r, "verdict": "PUBLIABLE", "aveugle": True})
        appro += [{"type": "reel", "fichier": "/x/h.mp4", "n": 900}, {"n": 900, "reponse": "retire par Hermes", "par": "hermes"}]
        jl(p["appro"], appro)
        if motifs:
            json.dump({"motifs": motifs}, open(p["verdict"], "w"))
        medias = [{"permalink": f"https://i/p{k}/", "timestamp": "2026-12-01T00:00:00+0000", "vues": med_compte} for k in range(6)]
        trials = []
        for k, v in enumerate(trial_vues):
            f = f"alwaysgraceblair_2026-11-{k + 1:02d}_REEL_1"
            jug.append({"reel": f, "verdict": "PUBLIABLE", "aveugle": True})
            medias.append({"permalink": f"https://i/t{k}/", "timestamp": "2026-12-05T00:00:00+0000", "vues": v})
            trials.append({"compte": "alwaysgraceblair", "fichier": f + ".mp4", "permalink": f"https://i/t{k}/"})
        jl(p["juge"], jug)
        if trials:
            jl(p["trials"], trials)
        json.dump({"comptes": [{"handle": "alwaysgraceblair", "medias": medias}]}, open(p["insights"], "w"))
        return d
    cas = [("bon", monter(10, 0, [200] * 5, 100), "VERT"),
           ("accord_89", monter(8, 2, [200] * 5, 100), "ROUGE"),          # 0.8 < 0.9
           ("trials_sous_mediane", monter(10, 0, [50] * 5, 100), "ROUGE"),
           ("pas_assez_de_verdicts", monter(9, 0, [200] * 5, 100), "ROUGE"),
           ("aucun_trial", monter(10, 0, [], 100), "ROUGE"),
           ("non_en_conversation_comptes", monter(5, 0, [200] * 5, 100, par_conversation=5), "VERT"),
           ("retrait_sans_parole_ignore", monter(9, 0, [200] * 5, 100, retrait_sans_parole=3), "ROUGE")]
    bon = True
    for nom, d, attendu in cas:
        s = evaluer(d, now)["statut"]
        print(("ok " if s == attendu else "KO ") + nom, s)
        bon = bon and s == attendu
    conv = evaluer(monter(0, 0, [], 100, par_conversation=5), now)
    ok_conv = conv["n_verdicts"] == 5 and conv["n_accords"] == 5
    print(("ok " if ok_conv else "KO ") + "cinq_non_en_conversation_lus", conv["n_verdicts"], conv["n_accords"])
    vide = evaluer(monter(0, 0, [], 100), now)
    ok_vide = vide["statut"] == "ROUGE" and vide["n_verdicts"] == 0 and vide["accord_ocyan"] == 0.0
    print(("ok " if ok_vide else "KO ") + "vide_honnete", vide["n_verdicts"])
    bon = bon and ok_conv and ok_vide
    print("FIABILITE_OK" if bon else "FIABILITE_KO")
    return 0 if bon else 1


def main(args):
    if "--tester" in args:
        return tester()
    if set(args) - {"--a-sec", "--json"}:
        print(__doc__.split("SORTIE")[0][-400:] + "\nUsage : juge_fiabilite.py [--a-sec] [--json] | --tester")
        return 3
    try:
        res = evaluer(E, datetime.datetime.now(datetime.timezone.utc))
        if "--a-sec" not in args:
            ecrire(res, chemins(E))
    except Panne as e:
        print(f"PANNE : {e}")
        return 2
    if "--json" in args:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    print(f"{res['statut']} accord_ocyan={res['accord_ocyan']} n_verdicts={res['n_verdicts']} trials_publiables={res['n_trials_publiables']} "
          f"trials_ok={res['trials_ok']}" + ("" if res["statut"] == "VERT" else " | " + " ; ".join(res["raisons"])))
    return 0 if res["statut"] == "VERT" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
