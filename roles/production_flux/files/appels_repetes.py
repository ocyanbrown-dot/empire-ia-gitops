#!/usr/bin/env python3
"""Appels de modèle répétés : candidats à devenir du code (règle d'Ocyan 15/12 : « dès que un même appel arrive deux
fois, il est automatiquement transformé en squelette »).

Sources (modules officiels, rien d'inventé) :
  1. Langfuse v4 (langfuse/langfuse), sur la tour : chaque génération tracée, lue par l'API officielle Observations v2
     (/api/public/v2/observations, type GENERATION), regroupée par nom + modèle + empreinte MD5 de l'entrée, sur 7 jours.
  2. La porte LLM (porte/logs/porte.jsonl) : champ « empreinte » de chaque appel, sur 7 jours.
Un appel vu 2 fois ou plus = candidat. Le rapport dit quoi, combien, qui l'appelle ; la conversion en code se fait par
le cache Prefect INPUTS (mêmes entrées = même résultat, sans modèle) puis par DSPy + GEPA une fois le juge vert.

Lancement (registre 104, FOCUS point 2, Ocyan 19/12 02:34Z « tout ce qu'on lance [...] doit être lancé à partir de
Nomad ») : flux Prefect « appels-repetes », toutes les 30 min, déposé sur la file « vps » du pool « eau » et pris par
le worker du VPS, lui-même job Nomad (prefect-worker, groupe vps). Contrainte : données : porte/logs/porte.jsonl
n'existe que sur le VPS. Déploiement au format officiel de Prefect (templates/prefect.yaml.j2, « prefect deploy
--all » du rôle), code lu dans le dossier du flux posé par ce rôle. Chaque exécution finie est comptée par l'exporteur
officiel de Prefect (prefect_flow_runs_terminal_total{flow_name="appels-repetes"}), lu par l'objectif Sloth
appels-repetes (slo/appels-repetes.yaml) : une source illisible fait échouer le flux.

  appels_repetes.py            rapport -> ~/empire-ia/etat/appels_repetes.json et .txt ; sonde Gatus reel-appels-repetes
                               générations déjà lues -> ~/empire-ia/etat/appels_repetes_generations.json (#728)
  appels_repetes.py --tester   essais sans réseau ; imprime REPETES_OK
"""
import base64
import hashlib
import http.client
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict

try:
    from prefect import flow
except ImportError:  # --tester, et le passage Ansible hors de l'environnement de Prefect
    flow = None

HOME = os.path.expanduser("~")
E = os.path.join(HOME, "empire-ia")
SORTIE = os.path.join(E, "etat/appels_repetes")
PORTE = os.path.join(E, "porte/logs/porte.jsonl")
POINTEUR = os.path.join(HOME, ".config/empire/gatus_pointer.sh")
JOURS = 7
LANGFUSE = os.environ.get("LANGFUSE_VPS", "http://127.0.0.1:13100")  # Langfuse de la tour, tunnel langfuse-vers-vps
CLES = os.path.join(HOME, ".config/empire/passage-langfuse.env")      # clés du projet, écrites par le rôle passage_litellm
PAGES_MAX = 200       # en pages pleines : au plus PAGES_MAX * PAGE générations lues
PAGE, PAGE_MIN = 250, 125  # 422 de Langfuse = ClickHouse à court de mémoire : page coupée en deux, jusqu'à PAGE_MIN
CHAMPS = "core,basic,io,model"  # groupes de champs demandés à l'API Observations v2
RELECTURE = 6 * 3600  # une génération arrive dans Langfuse après son début : les 6 dernières heures sont relues
TRANCHE = 86400       # lecture gardée jour par jour : un passage coupé reprend à la dernière tranche finie
NOM_FLUX = "appels-repetes"  # déploiement « appels-repetes » de templates/prefect.yaml.j2 (file vps, 30 min)


def lire_json(url, entetes=None, delai=30):
    rq = urllib.request.Request(url, headers=entetes or {})
    with urllib.request.urlopen(rq, timeout=delai) as r:
        return r.status, json.loads(r.read().decode() or "{}")


def cles_langfuse(chemin=CLES):
    vals = {}
    try:
        for ligne in open(chemin, encoding="utf-8"):
            if "=" in ligne and not ligne.lstrip().startswith("#"):
                k, v = ligne.strip().split("=", 1)
                vals[k] = v.strip().strip('"')
    except OSError:
        pass
    return (os.environ.get("LANGFUSE_PUBLIC_KEY") or vals.get("LANGFUSE_PUBLIC_KEY", ""),
            os.environ.get("LANGFUSE_SECRET_KEY") or vals.get("LANGFUSE_SECRET_KEY", ""))


def empreinte_entree(o):
    """-> (empreinte MD5, 160 premiers caractères) de l'entrée d'une génération."""
    entree = o.get("input")
    entree = entree if isinstance(entree, str) else json.dumps(entree, ensure_ascii=False, sort_keys=True)
    return hashlib.md5((entree or "").encode()).hexdigest(), (entree or "")[:160]


# Seuls champs lus par grouper() et par squelette.py (jour, nom, modèle).
CHAMPS_GARDES = ("name", "startTime", "start_time", "providedModelName", "provided_model_name", "model")


def alleger(o):
    """La génération réduite aux champs lus, avec l'empreinte et l'extrait de l'entrée. Gardées entières 7 jours, elles
    prenaient environ 2,3 Go sur le VPS (flux tué faute de mémoire le 30/12 à 00:15Z, issue #763) ; sans les textes,
    modelParameters (définitions d'outils) pesait encore 15 Mo par page de 250."""
    leger = {k: o[k] for k in CHAMPS_GARDES if k in o}
    leger["empreinte"], leger["extrait"] = empreinte_entree(o)
    return leger


def generations(depuis, jusqua, champs, lire=None, base=LANGFUSE, chemin_cles=CLES, garder=None):
    """-> (générations, cause ou None). API officielle Observations v2 de Langfuse (/api/public/v2/observations).
    Le Langfuse de la tour est en v4 (mode events_only par défaut) : plus rien n'est écrit dans l'ancienne table
    ClickHouse « observations » que ce script lisait avant le 19/12, d'où « Langfuse 0 » chaque jour (guide officiel
    « upgrade v3 to v4 »). Pagination par meta.cursor ; une page vide avec un curseur n'est pas la fin."""
    lire = lire or lire_json
    pub, sec = cles_langfuse(chemin_cles)
    if not (pub and sec):
        return [], "clés Langfuse absentes (%s)" % chemin_cles
    auth = {"Authorization": "Basic " + base64.b64encode(("%s:%s" % (pub, sec)).encode()).decode()}
    tout, curseur, page, limite, refus = [], None, 1, PAGE, 0
    while len(tout) < PAGES_MAX * PAGE and page <= PAGES_MAX * PAGE // PAGE_MIN:
        q = {"type": "GENERATION", "fromStartTime": depuis, "toStartTime": jusqua, "fields": champs, "limit": limite}
        if curseur:
            q["cursor"] = curseur
        url = "%s/api/public/v2/observations?%s" % (base.rstrip("/"), urllib.parse.urlencode(q))
        d = None
        for essai in (1, 2):  # 19/12 02:34 ET : « RemoteDisconnected » au milieu de la lecture ; un 2e essai, puis la page dite
            try:
                _, d = lire(url, auth, 60)
                break
            except urllib.error.HTTPError as e:
                if e.code == 422 and (limite > PAGE_MIN or refus < 3):  # « narrow your request » : même curseur, page réduite
                    refus = refus + 1 if limite == PAGE_MIN else 0
                    limite = max(PAGE_MIN, limite // 2)
                    time.sleep(5 * (refus + 1))
                    break
                return tout, "Langfuse HTTP %d sur /api/public/v2/observations (page %d)" % (e.code, page)
            except (OSError, ValueError, http.client.HTTPException) as e:
                if essai == 2:
                    return tout, "Langfuse injoignable : %s (page %d, %d générations lues avant)" % (
                        type(e).__name__, page, len(tout))
        if d is None:
            continue
        refus, page = 0, page + 1
        tout += [garder(o) for o in d.get("data") or []] if garder else d.get("data") or []  # page par page
        curseur = (d.get("meta") or {}).get("cursor")
        if not curseur:
            return tout, None
    return tout, "Langfuse : plus de %d générations, lecture coupée" % (PAGES_MAX * PAGE)


def grouper(observations):
    """-> candidats Langfuse : même nom + même modèle + même entrée (empreinte MD5) vus 2 fois ou plus."""
    n, ex, cle = Counter(), {}, {}
    for o in observations:
        empreinte, extrait = (o["empreinte"], o["extrait"]) if "empreinte" in o else empreinte_entree(o)
        modele = o.get("providedModelName") or o.get("provided_model_name") or o.get("model") or ""
        k = (o.get("name") or "(sans nom)", modele, empreinte)
        n[k] += 1
        ex.setdefault(k, extrait)
    return [{"source": "langfuse", "nom": k[0], "modele": k[1], "empreinte": k[2], "n": c, "extrait": ex[k]}
            for k, c in n.most_common(40) if c >= 2]


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def lire_cache(chemin):
    """-> (instant jusqu'où Langfuse est lu, générations allégées). Absent ou illisible = (0, []) : tout est relu."""
    try:
        with open(chemin, encoding="utf-8") as f:
            d = json.load(f)
        return float(d["lu_jusqua"]), [o for o in d["generations"] if isinstance(o, dict)]
    except (OSError, ValueError, KeyError, TypeError):
        return 0.0, []


def ecrire_cache(chemin, lu_jusqua, gardees):
    """Écriture entière ou rien (os.replace), lisible par son propriétaire seulement : les extraits viennent des traces."""
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    provisoire = chemin + ".tmp"
    with open(os.open(provisoire, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump({"lu_jusqua": lu_jusqua, "generations": gardees}, f, ensure_ascii=False)
    os.replace(provisoire, chemin)


def generations_gardees(maintenant, chemin):
    """-> (générations allégées de 7 jours, cause ou None), en ne lisant que ce qui manque au cache (issue #728).
    Relire 7 jours à chaque passage tenait la seule place du worker du VPS 10 à 30 min. Ce qui commence après le point
    de reprise est retiré du cache puis relu : rien n'est compté deux fois."""
    plus_vieux = maintenant - JOURS * 86400
    lu_jusqua, gardees = lire_cache(chemin)
    debut = max(plus_vieux, min(lu_jusqua, maintenant) - RELECTURE)
    de, a = iso(plus_vieux)[:19], iso(debut)[:19]
    gardees = [o for o in gardees if de <= str(o.get("startTime") or o.get("start_time") or "")[:19] < a]
    while debut < maintenant:
        fin = min(debut + TRANCHE, maintenant)
        lues, cause = generations(iso(debut), iso(fin), CHAMPS, garder=alleger)
        gardees += lues
        if cause:
            return gardees, cause
        ecrire_cache(chemin, fin, gardees)
        debut = fin
    return gardees, None


def langfuse(cache=None):
    """-> (liste de candidats, cause d'échec ou None), sur 7 jours. Lecture seule de Langfuse ; cache = fichier des
    générations déjà lues, sans lui les 7 jours sont relus."""
    now = int(time.time())
    if cache:
        obs, cause = generations_gardees(now, cache)
    else:
        obs, cause = generations(iso(now - JOURS * 86400), iso(now), CHAMPS, garder=alleger)
    return grouper(obs), cause


def porte(lignes, maintenant):
    """-> candidats de la porte : même empreinte vue 2 fois ou plus sur 7 jours, avec l'appelant.
    Seuls les appels d'inférence comptent (champ « inference » de la porte) : un GET de quota ou de liste de modèles
    n'est pas un appel de modèle. Chaque groupe dit combien d'appels ont reçu une réponse (statut ok) et combien ont
    été refusés avant le modèle (garde, verrou, 429), son chemin, son modèle, son rôle, et sa première et dernière heure."""
    compte, qui, statuts, quoi, bornes = Counter(), defaultdict(Counter), defaultdict(Counter), {}, {}
    # Signature de chaque groupe, pour trouver son émetteur sans lire le corps (la porte ne le garde pas) : jetons
    # d'entrée et de sortie médians, voie (proxy, bibliothèque, cli) et écart médian entre deux appels.
    jet_e, jet_s, voies, instants = defaultdict(list), defaultdict(list), defaultdict(Counter), defaultdict(list)
    for d in lignes:
        e = d.get("empreinte")
        if d.get("inference") is False:
            continue
        brut = d.get("ts") or d.get("t") or d.get("date")
        ts = brut
        if isinstance(ts, str):
            try:
                ts = time.mktime(time.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S"))
            except ValueError:
                ts = None
        if not e or (isinstance(ts, (int, float)) and maintenant - ts > JOURS * 86400):
            continue
        compte[e] += 1
        qui[e][d.get("appelant") or d.get("caller") or "inconnu"] += 1
        statuts[e][d.get("statut") or "?"] += 1
        tk = d.get("tokens") if isinstance(d.get("tokens"), dict) else {}
        if isinstance(tk.get("entree"), (int, float)):
            jet_e[e].append(tk["entree"])
        if isinstance(tk.get("sortie"), (int, float)):
            jet_s[e].append(tk["sortie"])
        voies[e][d.get("voie") or "?"] += 1
        if isinstance(ts, (int, float)):
            instants[e].append(ts)
        quoi.setdefault(e, {"chemin": d.get("chemin"), "modele": d.get("modele"), "role": d.get("role"),
                            "outils": d.get("outils")})
        if isinstance(brut, str):
            b = bornes.setdefault(e, [brut[:16], brut[:16]])
            b[0], b[1] = min(b[0], brut[:16]), max(b[1], brut[:16])
    def med(v):
        v = sorted(v)
        return v[len(v) // 2] if v else None

    def ecart(v):
        v = sorted(v)
        return round(med([b - a for a, b in zip(v, v[1:])]) / 60, 1) if len(v) > 1 else None
    return [dict({"source": "porte", "empreinte": e, "n": n, "appelants": dict(qui[e]), "statuts": dict(statuts[e]),
                  "servis": statuts[e].get("ok", 0), "de": (bornes.get(e) or [None, None])[0],
                  "a": (bornes.get(e) or [None, None])[1], "jetons_entree_med": med(jet_e[e]),
                  "jetons_sortie_med": med(jet_s[e]), "voies": dict(voies[e]), "ecart_med_min": ecart(instants[e])},
                 **quoi.get(e, {}))
            for e, n in compte.most_common() if n >= 2]


def ligne_groupe(c):
    """Une ligne lisible pour un groupe de la porte (rapport et squelette.txt)."""
    return ("porte %5d fois (%d servis par le modèle)  appelant %s, rôle %s, %s %s, de %s à %s,"
            " jetons médians %s entrée / %s sortie, un appel toutes les %s min"
            % (c["n"], c.get("servis", 0), ", ".join("%s %d" % kv for kv in sorted(c["appelants"].items(), key=lambda kv: -kv[1])),
               c.get("role") or "?", c.get("modele") or "?", "avec outils" if c.get("outils") else "sans outils",
               c.get("de") or "?", c.get("a") or "?", c.get("jetons_entree_med", "?"), c.get("jetons_sortie_med", "?"),
               c.get("ecart_med_min", "?")))


def lire_porte():
    out = []
    try:
        with open(PORTE, encoding="utf-8") as f:
            for l in f:
                try:
                    out.append(json.loads(l))
                except ValueError:
                    pass
    except OSError as e:
        return out, "porte.jsonl illisible (%s)" % type(e).__name__
    return out, None


def executer():
    """-> (code, relevé). Lit Langfuse et la porte, écrit le rapport, pousse la sonde Gatus si son pointeur est là."""
    lf, cause_lf = langfuse(SORTIE + "_generations.json")
    lignes, cause_p = lire_porte()
    po = porte(lignes, time.time())
    res = {"jours": JOURS, "date": time.strftime("%Y-%m-%dT%H:%M:%S"), "langfuse": lf, "porte": po,
           "causes": [c for c in (cause_lf, cause_p) if c]}
    os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
    json.dump(res, open(SORTIE + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    t = ["Appels de modèle répétés sur %d jours (candidats à devenir du code) :" % JOURS]
    for c in lf[:15]:
        t.append("  Langfuse  %3d fois  %s (%s) : %s" % (c["n"], c["nom"], c["modele"] or "?", c["extrait"][:90].replace("\n", " ")))
    for c in po[:15]:
        t.append("  " + ligne_groupe(c))
    if not lf and not po:
        t.append("  aucun appel répété trouvé")
    for c in res["causes"]:
        t.append("  NON LU : " + c)
    open(SORTIE + ".txt", "w", encoding="utf-8").write("\n".join(t) + "\n")
    print("\n".join(t))
    ok = not res["causes"]
    if os.path.exists(POINTEUR):
        subprocess.run([POINTEUR, "reel-appels-repetes", "true" if ok else "false"], capture_output=True, timeout=20)
    return (0 if ok else 1), res


def rapport():
    return executer()[0]


if flow is not None:
    @flow(name=NOM_FLUX, log_prints=True, retries=1, retry_delay_seconds=120, timeout_seconds=900)
    def appels_repetes():
        """Flux Prefect : une source illisible (Langfuse ou porte) fait échouer l'exécution, comptée par Sloth."""
        _, res = executer()
        if res["causes"]:
            raise RuntimeError("; ".join(res["causes"]))
        return {"langfuse": len(res["langfuse"]), "porte": len(res["porte"])}
else:
    appels_repetes = None


def tester():
    ko = []
    now = time.time()
    lignes = [{"empreinte": "a", "appelant": "texte", "ts": now - 10, "statut": "ok"},
              {"empreinte": "a", "appelant": "texte", "ts": now - 20, "statut": "verrou"},
              {"empreinte": "b", "appelant": "juge", "ts": now - 30},
              {"empreinte": "g", "inference": False, "ts": now - 5}, {"empreinte": "g", "inference": False, "ts": now - 6},
              {"empreinte": "c", "ts": now - 9 * 86400}, {"empreinte": "c", "ts": now - 9 * 86400}]
    p = porte(lignes, now)
    if [x["empreinte"] for x in p] != ["a"] or p[0]["n"] != 2 or p[0]["appelants"] != {"texte": 2} \
            or p[0]["servis"] != 1 or "servis par le modèle" not in ligne_groupe(p[0]):
        ko.append("porte:%s" % p)
    g = grouper([{"name": "j", "input": "x"}, {"name": "j", "input": "x"}, {"name": "j", "input": "y"}])
    if len(g) != 1 or g[0]["n"] != 2:
        ko.append("grouper:%s" % g)
    print("REPETES_OK" if not ko else "REPETES_KO " + " ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    sys.exit(rapport())
