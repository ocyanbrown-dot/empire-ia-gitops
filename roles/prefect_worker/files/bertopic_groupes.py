#!/usr/bin/env python3
"""Registre 584 : BERTopic (MaartenGr/BERTopic, MIT, 0.17.4) regroupe par le sens les appels de modèle des 7 derniers
jours, sans aucun appel de LLM (Ocyan 17/12 13:20 « je veux plus d'appels, c'est du code maintenant », FOCUS point 2).

Colle seulement, modules officiels :
  - Langfuse v4 (langfuse/langfuse) : générations lues par l'API officielle Observations v2 (/api/public/v2/observations,
    type GENERATION, pagination meta.cursor), comme appels_repetes.generations() du rôle production_flux ;
  - Vecteurs du modèle d'embedding local nomic-embed-text, via la porte LiteLLM d'embeddings (groupe embed-router du job
    porte-litellm, 100.64.0.1:4001), API OpenAI /v1/embeddings. La porte répartit sur les embedders de chaque appareil
    (ollama-embed) et met à l'écart un appareil en échec ; l'ancien point unique honcho-ollama:11434 de la tour est
    mort (28/12, docs/erreurs_connues/embeddings_nomic.md). Préfixe de tâche « clustering: » de la doc de nomic-embed-text.
    Un modèle d'embedding n'est pas un LLM : il ne génère aucun texte (permis partout, docs/DECISIONS.md [D-23]) ;
  - BERTopic : fit_transform(textes, embeddings=vecteurs précalculés), réduction PCA et regroupement HDBSCAN de
    scikit-learn (installation légère de la doc de BERTopic : ni sentence-transformers, ni torch, ni umap-learn, ni le
    paquet hdbscan), mots de chaque groupe par c-TF-IDF. Toute représentation par LLM (OpenAI, LiteLLM, Cohere,
    LangChain, LlamaCPP, TextGeneration) reste OFF (docs/fonctionnalites/bertopic.md) ;
  - Prefect (PrefectHQ/prefect) : déploiement sans machine imposée sur la file « nomad » du pool « eau », code tiré du
    dépôt Git (branche valide), une exécution à la fois, toutes les heures, étiquette « reprise », nouveaux essais,
    résultat du regroupement persisté (cache INPUTS + TASK_SOURCE + RUN_ID, stockage partagé de fuites_depot.py) ;
  - Gatus : battement externe squelette_bertopic-groupes (70 min), rouge tout de suite si une étape échoue.

Sortie : ~/empire-ia/etat/groupes_bertopic.json et .txt de la machine qui exécute, et l'artefact Prefect
« groupes-bertopic » (lisible de toute machine dans Prefect). Chaque groupe : nombre d'appels, mots, 3 exemples, noms
et modèles des générations. Un groupe qui revient devient candidat au squelette (DSPy + GEPA, registre 261).

Adresses (coordination 19/12 08:53Z, décision prise pour Ocyan : maillage privé seulement, jamais public) : Langfuse,
Ollama et Gatus sont lus par le maillage Headscale, relayés par tailscale serve --tcp (rôle maillage_serve) vers
127.0.0.1 de leur machine : Langfuse 100.64.0.2:3100 et Ollama 100.64.0.2:11434 (tour), Gatus 100.64.0.1:8090 (VPS).
Toute machine du maillage (tour, portable WSL2) peut donc prendre l'exécution. Le déploiement les donne au worker par
ses variables (EMPIRE_LANGFUSE_URL, EMPIRE_GATUS_URL, EMPIRE_OLLAMA_URL, tirées de maillage_ip). Un service qui ne
répond pas donne une cause qui nomme la machine, l'adresse et le relais (docs/erreurs_connues/prefect_worker.md).

  bertopic_groupes.py --deployer-nomad --pool eau [--langfuse URL --gatus URL --ollama URL]
                                                    déploiement Prefect (file nomad, toutes les heures)
  bertopic_groupes.py --tester                      essais sans réseau ni BERTopic ; imprime BERTOPIC_OK
  bertopic_groupes.py                               une exécution hors Prefect (essai à la main sur la tour)
"""
import argparse
import base64
import http.client
import json
import math
import os
import platform
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import fuites_depot  # noqa: E402  (même dossier : stockage partagé des résultats de Prefect, déjà en service)

DEPOT = fuites_depot.DEPOT
BRANCHE = fuites_depot.BRANCHE
NOM_FLUX = "bertopic-groupes"
NOM_NOMAD = "bertopic-groupes-nomad"
# contrainte : logiciel : BERTopic et scikit-learn ne sont installés que dans le Python du worker Prefect du groupe
# linux du job Nomad prefect-worker (rôle prefect_worker, « uv tool install --with bertopic », la tour aujourd'hui) ;
# le worker Docker et le worker Windows de l'EliteBook, qui écoutent aussi la file « nomad », n'ont ni BERTopic ni les
# clés Langfuse : du 19/12 20:51Z au 23:51Z chaque exécution y a échoué (« clés Langfuse absentes … EliteBook840G8 »,
# panne connue 36 de docs/erreurs_connues/prefect_worker.md). File « tour » : celle du worker linux de la tour.
FILE_NOMAD = "tour"
ENTREE_DEPOT = "roles/prefect_worker/files/bertopic_groupes.py:bertopic_groupes"
INTERVALLE_S = 3600
# Ancre fixe (29/12) : sans elle, chaque redéploiement du rôle repousse le passage suivant d'une heure (#755).
ANCRE = datetime(2026, 1, 1, 0, 27, tzinfo=timezone.utc)
ETIQUETTES = ["reprise"]
PREMIERE = "1"
JOURS = 7
PAGES_MAX = 200
PAGE, PAGE_MIN = 250, 125  # 422 de Langfuse = ClickHouse à court de mémoire : page coupée en deux, jusqu'à PAGE_MIN
PART_CPU = 0.85
# Adresses du maillage privé (host_vars maillage_ip : VPS 100.64.0.1, tour 100.64.0.2), relayées par tailscale serve
# (rôle maillage_serve) ; le déploiement les redonne par EMPIRE_LANGFUSE_URL, EMPIRE_GATUS_URL et EMPIRE_OLLAMA_URL.
# OLLAMA = porte LiteLLM d'embeddings (groupe embed-router de porte-litellm, 100.64.0.1:4001), répartie sur les appareils,
# et NON plus un embedder unique : EMPIRE_OLLAMA_URL garde son nom (moins de remous au déploiement) mais vise la porte.
LANGFUSE = "http://100.64.0.2:3100"
GATUS = "http://100.64.0.1:8090"
OLLAMA = "http://100.64.0.1:4001"
RELAIS = "relais tailscale serve du rôle maillage_serve"   # Langfuse et Gatus : encore relayés par maillage_serve
RELAIS_EMBED = "porte LiteLLM d'embeddings (groupe embed-router de porte-litellm, 100.64.0.1:4001)"  # vecteurs seulement
CLE_GATUS = "squelette_bertopic-groupes"   # groupe squelette, nom bertopic-groupes (rôle prefect_worker, 61-bertopic)
MODELE_VECTEURS = "nomic-embed-text"
PREFIXE = "clustering: "                   # préfixe de tâche de nomic-embed-text pour le regroupement
# 20/12 01:20Z, tour chargée (95 %) : un lot de 32 textes de 6 000 caractères dépassait 120 s sur Ollama (CPU) et
# l'exécution échouait. Le début du message suffit à dire son sens ; lots plus petits, délai par lot plus long.
# 29/12 (#755) : la porte coupe chaque appareil à 10 s ; un lot de 16 en prend 12 à 16 sur l'EliteBook, un lot de 4, 3 à 5.
LOT = 4
CARACTERES_MAX = 2000
DELAI_LOT_S = 300
# Le relais tailscale serve peut couper une connexion (ConnectionReset/URLError) sous charge : on réessaie le MÊME lot
# quelques fois avec un recul court avant d'abandonner l'exécution. Les lots déjà reçus restent dans le cache, donc un
# réessai ne recalcule rien. Complète la reprise de tâche de Prefect (ESSAIS/DELAIS_S), qui reprend l'exécution entière.
EMBED_ESSAIS_LOT = 5
EMBED_RECUL_LOT_S = 8
MIN_TEXTES = 4                             # en dessous, aucun regroupement possible (PCA et HDBSCAN)
SORTIE = os.path.join(os.path.expanduser("~"), "empire-ia", "etat")
CACHE_VECTEURS = "vecteurs_bertopic.jsonl"   # dans le dossier de sortie de la machine qui exécute (la tour)
ESSAIS = 2
DELAIS_S = [60, 300]

try:
    from prefect import flow, task
    from prefect.cache_policies import INPUTS, NO_CACHE, RUN_ID, TASK_SOURCE
except ImportError:  # --tester et essais hors de l'environnement de Prefect
    flow = None
    task = None


def coeurs(n):
    """85 % des cœurs de la machine qui exécute, au moins un (plafond d'Ocyan pour la tour et le portable)."""
    return max(1, int(math.floor((n or 1) * PART_CPU)))


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def lire_json(url, entetes=None, delai=30):
    rq = urllib.request.Request(url, headers=entetes or {})
    with urllib.request.urlopen(rq, timeout=delai) as r:
        return r.status, json.loads(r.read().decode() or "{}")


def poster_json(url, corps, delai=120):
    rq = urllib.request.Request(url, data=json.dumps(corps).encode(), method="POST",
                                headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(rq, timeout=delai) as r:
        return json.loads(r.read().decode() or "{}")


def pousser_post(url, entetes):
    urllib.request.urlopen(urllib.request.Request(url, method="POST", headers=entetes), timeout=10).read()


def alleger(o):
    """Ce que le flux utilise d'une génération : son texte, son nom, son modèle. Gardées entières (consigne système,
    sortie, métadonnées), 9 849 générations prenaient environ 1,7 Go et le noyau a tué le flux à 3 072 Mo (29/12)."""
    garde = {k: o[k] for k in ("id", "name", "providedModelName", "model") if k in o}
    garde["input"] = texte_entree(o)[:CARACTERES_MAX]  # le reste ne sert à aucun vecteur (3 081 Mo le 29/12 à 16:31Z)
    return garde


def generations(depuis, jusqua, env, lire=None, base=LANGFUSE, machine=None):
    """-> (générations, cause ou None). API officielle Observations v2 de Langfuse, même lecture que
    appels_repetes.generations() ; clés du projet par l'environnement du worker (variable Nomad, jamais dans Git)."""
    lire = lire or lire_json
    machine = machine or platform.node()
    pub, sec = env.get("LANGFUSE_PUBLIC_KEY", ""), env.get("LANGFUSE_SECRET_KEY", "")
    if not (pub and sec):
        return [], ("clés Langfuse absentes de l'environnement du worker sur %s (variable Nomad "
                    "nomad/jobs/prefect-worker/linux/prefect)" % machine)
    auth = {"Authorization": "Basic " + base64.b64encode(("%s:%s" % (pub, sec)).encode()).decode()}
    tout, curseur, page, limite, refus = [], None, 1, PAGE, 0
    while len(tout) < PAGES_MAX * PAGE and page <= PAGES_MAX * PAGE // PAGE_MIN:
        q = {"type": "GENERATION", "fromStartTime": depuis, "toStartTime": jusqua, "fields": "core,basic,io,model",
             "limit": limite}
        if curseur:
            q["cursor"] = curseur
        url = "%s/api/public/v2/observations?%s" % (base.rstrip("/"), urllib.parse.urlencode(q))
        d = None
        for essai in (1, 2):  # une coupure au milieu de la lecture (vue le 19/12) : un 2e essai, puis la page dite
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
                    return tout, ("Langfuse injoignable sur %s depuis %s : %s (page %d, %d générations lues avant ; "
                                  "%s, port 3100 de la tour)" % (base, machine, type(e).__name__, page, len(tout),
                                                                RELAIS))
        if d is None:
            continue
        refus, page = 0, page + 1
        tout += [alleger(o) for o in d.get("data") or []]
        curseur = (d.get("meta") or {}).get("cursor")
        if not curseur:
            return tout, None
    return tout, "Langfuse : plus de %d générations, lecture coupée (générations oubliées)" % (PAGES_MAX * PAGE)


def _contenu(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return " ".join(p.get("text", "") for p in c if isinstance(p, dict) and isinstance(p.get("text"), str)).strip()
    return ""


def texte_entree(o):
    """Le texte qui change d'un appel à l'autre : le dernier message de l'utilisateur (la consigne système, identique
    partout, rangerait tous les appels dans un seul groupe). Entrée brute sinon."""
    e = o.get("input")
    if isinstance(e, dict) and isinstance(e.get("messages"), list):
        e = e["messages"]
    if isinstance(e, list):
        for m in reversed(e):
            if isinstance(m, dict) and m.get("role") == "user":
                t = _contenu(m.get("content"))
                if t:
                    return t
        return json.dumps(e, ensure_ascii=False, sort_keys=True) if e else ""
    if isinstance(e, str):
        return e
    return "" if e is None else json.dumps(e, ensure_ascii=False, sort_keys=True)


def adresse_ollama(env):
    """-> (adresse, cause). EMPIRE_OLLAMA_URL (donnée par le déploiement), sinon l'adresse du maillage de la tour :
    la même sur toute machine, plus aucune lecture du Docker local (chemin d'avant, valable sur la tour seulement)."""
    return (env.get("EMPIRE_OLLAMA_URL") or OLLAMA).rstrip("/"), None


def cle_vecteur(texte, modele=MODELE_VECTEURS):
    """Empreinte de ce qui est envoyé à Ollama : même modèle, même préfixe, même début de texte = même vecteur."""
    import hashlib
    return hashlib.sha256(("%s\n%s%s" % (modele, PREFIXE, texte[:CARACTERES_MAX])).encode("utf-8")).hexdigest()


def lire_cache(chemin):
    """{empreinte: vecteur} du fichier JSONL (une ligne par vecteur, la dernière gagne) ; absent ou abîmé = vide."""
    vus = {}
    if not chemin:
        return vus
    try:
        with open(chemin, encoding="utf-8") as f:
            for ligne in f:
                try:
                    d = json.loads(ligne)
                    vus[d["k"]] = d["v"]
                except (ValueError, KeyError, TypeError):
                    continue  # ligne coupée par un arrêt en cours d'écriture
    except OSError:
        pass
    return vus


def vecteurs(textes, url, poster=None, lot=LOT, modele=MODELE_VECTEURS, cache=None, dormir=None):
    """-> (vecteurs alignés sur textes, cause). Chaque texte unique n'est envoyé qu'une fois, et jamais deux fois d'une
    heure à l'autre (squelette, FOCUS point 2 : le même appel deux fois devient gratuit) : chaque vecteur reçu est
    ajouté tout de suite au fichier cache (JSONL), une exécution coupée garde donc ce qu'elle a déjà calculé ; à la
    fin, le fichier est réécrit avec les seuls textes de la fenêtre de 7 jours (taille bornée)."""
    poster = poster or poster_json
    dormir = dormir or time.sleep
    uniques = list(dict.fromkeys(textes))
    gardes = lire_cache(cache)
    cles = {t: cle_vecteur(t, modele) for t in uniques}
    # Une seule fois par clé : deux textes au même début (CARACTERES_MAX) ont le même vecteur (#755).
    premiers = {}
    for t in uniques:
        premiers.setdefault(cles[t], t)
    a_faire = [t for k, t in premiers.items() if k not in gardes]
    ajout = None
    if cache and a_faire:
        os.makedirs(os.path.dirname(cache) or ".", exist_ok=True)
        ajout = open(cache, "a", encoding="utf-8")
    try:
        for i in range(0, len(a_faire), lot):
            part = a_faire[i:i + lot]
            r = None
            for essai in range(1, EMBED_ESSAIS_LOT + 1):
                try:
                    r = poster(url.rstrip("/") + "/v1/embeddings",
                               {"model": modele, "input": [PREFIXE + t[:CARACTERES_MAX] for t in part]}, DELAI_LOT_S)
                    break
                except (OSError, ValueError, http.client.HTTPException) as e:
                    if essai == EMBED_ESSAIS_LOT:
                        return None, "vecteurs %s injoignables via %s depuis %s (%s après %d essais, lot %d sur %d, %d déjà en cache ; %s)" % (
                            modele, url, platform.node(), type(e).__name__, EMBED_ESSAIS_LOT, i // lot + 1, -(-len(a_faire) // lot), len(uniques) - len(a_faire), RELAIS_EMBED)
                    dormir(EMBED_RECUL_LOT_S * essai)
            # Réponse OpenAI /v1/embeddings : {"data": [{"embedding": [...], "index": i}, ...]} → aligné par index.
            emb = [d.get("embedding") for d in sorted(r.get("data") or [], key=lambda d: d.get("index", 0))]
            if len(emb) != len(part):
                return None, "vecteurs %s : %d reçus pour %d textes (lot %d)" % (modele, len(emb), len(part), i // lot + 1)
            gardes.update((cles[t], v) for t, v in zip(part, emb))
            if ajout:
                for t, v in zip(part, emb):
                    ajout.write(json.dumps({"k": cles[t], "v": v}) + "\n")
                ajout.flush()
    finally:
        if ajout:
            ajout.close()
    if cache:
        fd, provisoire = tempfile.mkstemp(dir=os.path.dirname(cache) or ".", prefix=".vecteurs")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            for k in premiers:
                f.write(json.dumps({"k": k, "v": gardes[k]}) + "\n")
        os.replace(provisoire, cache)
    return [gardes[cles[t]] for t in textes], None


def reglages(n, nb_coeurs):
    """Réglages de BERTopic (docs/fonctionnalites/bertopic.md) : aucun LLM, groupe dès 2 appels de même sens."""
    return {"representation_model": None, "min_topic_size": 2, "min_cluster_size": 2,
            "n_components": max(1, min(5, n - 1)), "random_state": 42, "n_jobs": coeurs(nb_coeurs),
            "calculate_probabilities": False}


def fabrique_bertopic(n, nb_coeurs):
    """Le vrai modèle : BERTopic avec PCA et HDBSCAN de scikit-learn, vecteurs précalculés."""
    from bertopic import BERTopic
    from sklearn.cluster import HDBSCAN
    from sklearn.decomposition import PCA
    r = reglages(n, nb_coeurs)
    return BERTopic(umap_model=PCA(n_components=r["n_components"], random_state=r["random_state"]),
                    hdbscan_model=HDBSCAN(min_cluster_size=r["min_cluster_size"], n_jobs=r["n_jobs"]),
                    min_topic_size=r["min_topic_size"], representation_model=r["representation_model"],
                    calculate_probabilities=r["calculate_probabilities"])


def regrouper(textes, vecs, fabrique=None, nb_coeurs=None):
    """-> {"sujets": [sujet par texte], "mots": [[sujet, [mots]], ...]} (sérialisable en JSON pour la persistance)."""
    nb_coeurs = nb_coeurs or os.cpu_count()
    modele = (fabrique or fabrique_bertopic)(len(textes), nb_coeurs)
    try:
        import numpy
        vecs = numpy.asarray(vecs, dtype="float32")
    except ImportError:
        pass
    try:
        from threadpoolctl import threadpool_limits  # livré avec scikit-learn : borne BLAS et OpenMP
        borne = threadpool_limits(limits=coeurs(nb_coeurs))
    except ImportError:
        borne = None
    try:
        sujets, _ = modele.fit_transform(textes, embeddings=vecs)
    finally:
        if borne is not None:
            borne.unregister()
    sujets = [int(s) for s in sujets]
    mots = [[s, [m for m, _ in (modele.get_topic(s) or [])][:8]] for s in sorted(set(sujets)) if s != -1]
    return {"sujets": sujets, "mots": mots}


def resumer(gardes, textes, regroupement):
    """Groupes, du plus gros au plus petit, avec mots, 3 exemples, noms et modèles des générations."""
    mots = {s: m for s, m in regroupement["mots"]}
    par = {}
    for o, t, s in zip(gardes, textes, regroupement["sujets"]):
        if s == -1:
            continue
        g = par.setdefault(s, {"groupe": s, "n": 0, "mots": mots.get(s, []), "exemples": [], "noms": Counter(),
                               "modeles": Counter()})
        g["n"] += 1
        if len(g["exemples"]) < 3 and t[:160] not in g["exemples"]:
            g["exemples"].append(t[:160])
        g["noms"][o.get("name") or "(sans nom)"] += 1
        g["modeles"][o.get("providedModelName") or o.get("model") or "?"] += 1
    groupes = sorted(par.values(), key=lambda g: -g["n"])
    for g in groupes:
        g["noms"], g["modeles"] = dict(g["noms"]), dict(g["modeles"])
    return groupes, sum(1 for s in regroupement["sujets"] if s == -1)


def squelette_langfuse(dossier):
    """Générations Langfuse sur 7 jours selon squelette.json, si ce fichier est sur cette machine (VPS), sinon None."""
    try:
        s = json.load(open(os.path.join(dossier, "squelette.json"), encoding="utf-8"))
        return sum(int(j.get("langfuse") or 0) for j in (s.get("jours") or {}).values())
    except (OSError, ValueError, AttributeError, TypeError):
        return None


def ecrire(res, dossier):
    os.makedirs(dossier, exist_ok=True)
    t = ["BERTOPIC : appels de modèle des %d derniers jours regroupés par le sens, sans LLM (écrit %s sur %s)"
         % (JOURS, res["date"], res["machine"]),
         "  générations lues dans Langfuse : %d ; textes regroupés : %d ; isolés : %d ; appels de LLM : 0"
         % (res["generations_lues"], res["documents"], res["isoles"]),
         "  vecteurs : %s" % res["vecteurs"]]
    for g in res["groupes"][:15]:
        t.append("  groupe %3d  %5d appels  mots : %s  noms : %s  ex. : %s" % (
            g["groupe"], g["n"], ", ".join(g["mots"][:5]), ", ".join("%s %d" % kv for kv in g["noms"].items()),
            (g["exemples"][0] if g["exemples"] else "")[:90].replace("\n", " ")))
    if not res["groupes"] and not res["causes"]:
        t.append("  aucun groupe de même sens (%s)" % (res.get("note") or "tous les appels sont isolés"))
    for c in res["causes"]:
        t.append("  NON FAIT : " + c)
    t.append("  battement Gatus bertopic-groupes : %s" % res.get("battement", "?"))
    for ext, contenu in ((".json", json.dumps(res, ensure_ascii=False, indent=1)), (".txt", "\n".join(t) + "\n")):
        fd, provisoire = tempfile.mkstemp(dir=dossier, prefix=".groupes_bertopic")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(contenu)
        os.replace(provisoire, os.path.join(dossier, "groupes_bertopic" + ext))
    return "\n".join(t)


def battre(env, vert, raison, pousser=None):
    jeton = env.get("GATUS_TOKEN", "")
    if not jeton:
        return "jeton Gatus absent de l'environnement : battement non envoyé"
    gatus = (env.get("EMPIRE_GATUS_URL") or GATUS).rstrip("/")
    q = urllib.parse.urlencode({"success": "true" if vert else "false", "error": raison[:200]})
    try:
        (pousser or pousser_post)("%s/api/v1/endpoints/%s/external?%s" % (gatus, CLE_GATUS, q),
                                  {"Authorization": "Bearer " + jeton})
        return "envoyé (%s)" % ("vert" if vert else "rouge")
    except Exception as e:  # noqa: BLE001 (le relevé est écrit même si Gatus ne répond pas)
        return "Gatus injoignable sur %s depuis %s (%s ; %s, port 8090 du VPS)" % (
            gatus, platform.node(), type(e).__name__, RELAIS)


def executer(env, dossier=None, lire=None, poster=None, pousser=None, fabrique=None, maintenant=None, etapes=None):
    """Une exécution complète : lire, vecteurs, regroupement, fichier, battement. Rend le relevé (jamais d'exception)."""
    etapes = etapes or {}
    dossier = dossier or SORTIE
    maintenant = time.time() if maintenant is None else maintenant
    machine = platform.node()
    base = (env.get("EMPIRE_LANGFUSE_URL") or LANGFUSE).rstrip("/")
    res = {"date": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(maintenant)), "machine": machine, "jours": JOURS,
           "generations_lues": 0, "documents": 0, "isoles": 0, "appels_llm": 0, "groupes": [], "causes": [],
           "vecteurs": "%s (Ollama, préfixe « %s »)" % (MODELE_VECTEURS, PREFIXE.strip()),
           "regroupement": "BERTopic %s : PCA puis HDBSCAN de scikit-learn, mots par c-TF-IDF, aucune représentation LLM"
                           % "0.17.4"}
    lire_gen = etapes.get("lire") or (lambda d, j: generations(d, j, env, lire=lire, base=base, machine=machine))
    obs, cause = lire_gen(iso(maintenant - JOURS * 86400), iso(maintenant))
    res["generations_lues"] = len(obs)
    sq = squelette_langfuse(dossier)
    res["squelette_langfuse_7j"] = sq if sq is not None else "squelette.json absent sur cette machine"
    if cause:
        res["causes"].append(cause)
    gardes, textes = [], []
    for o in obs:
        t = texte_entree(o)
        if t.strip():
            gardes.append(o)
            textes.append(t)
    res["documents"] = len(textes)
    if not res["causes"] and len(textes) < MIN_TEXTES:
        res["note"] = "%d textes seulement, moins de %d : rien à regrouper" % (len(textes), MIN_TEXTES)
        res["isoles"] = len(textes)
    elif not res["causes"]:
        url, cause = adresse_ollama(env)
        vecs = None
        if cause:
            res["causes"].append(cause)
        else:
            calc = etapes.get("vecteurs") or (lambda t, u: vecteurs(t, u, poster=poster,
                                                                     cache=os.path.join(dossier, CACHE_VECTEURS)))
            vecs, cause = calc(textes, url)
            if cause:
                res["causes"].append(cause)
        if vecs is not None:
            try:
                rg = (etapes.get("regrouper") or (lambda t, v: regrouper(t, v, fabrique=fabrique)))(textes, vecs)
                res["groupes"], res["isoles"] = resumer(gardes, textes, rg)
            except ImportError as e:
                res["causes"].append("BERTopic absent de l'environnement de Prefect sur %s (%s)" % (machine, e))
            except ValueError as e:  # vocabulaire vide, trop peu de points pour PCA ou HDBSCAN
                res["causes"].append("BERTopic a refusé les données : %s" % str(e)[:200])
    vert = not res["causes"]
    res["battement"] = battre(env, vert, "" if vert else res["causes"][0], pousser=pousser)
    print(ecrire(res, dossier))
    return res


if flow is not None:
    @task(name="lire-langfuse", cache_policy=NO_CACHE, persist_result=False, retries=ESSAIS,
          retry_delay_seconds=DELAIS_S)
    def lire_langfuse(depuis, jusqua):
        return generations(depuis, jusqua, os.environ, base=(os.environ.get("EMPIRE_LANGFUSE_URL") or LANGFUSE))

    @task(name="vecteurs-nomic", cache_policy=NO_CACHE, persist_result=False, retries=ESSAIS,
          retry_delay_seconds=DELAIS_S)
    def vecteurs_nomic(textes, url):
        return vecteurs(textes, url, cache=os.path.join(SORTIE, CACHE_VECTEURS))

    # Le regroupement est l'étape longue : persisté (json), il n'est pas refait par une exécution reprise.
    @task(name="regrouper-bertopic", cache_policy=INPUTS + TASK_SOURCE + RUN_ID, cache_expiration=timedelta(hours=2),
          persist_result=True, result_serializer="json", timeout_seconds=2700)
    def regrouper_bertopic(textes, vecs):
        if hasattr(os, "nice"):
            os.nice(19)  # calcul de fond, jamais devant les services de la machine
        return regrouper(textes, vecs)

    @flow(name=NOM_FLUX, log_prints=True, retries=1, retry_delay_seconds=300)
    def bertopic_groupes():
        stockage = fuites_depot.stockage_resultats()
        etape = regrouper_bertopic.with_options(result_storage=stockage) if stockage is not None else regrouper_bertopic
        res = executer(os.environ, etapes={"lire": lire_langfuse, "vecteurs": vecteurs_nomic, "regrouper": etape})
        try:
            from prefect.artifacts import create_markdown_artifact
            create_markdown_artifact(key="groupes-bertopic", markdown="```\n%s\n```" % open(
                os.path.join(SORTIE, "groupes_bertopic.txt"), encoding="utf-8").read(),
                description="Appels de modèle regroupés par le sens (BERTopic, registre 584)")
        except Exception as e:  # noqa: BLE001 (l'artefact n'est qu'une vue ; le fichier et Gatus font foi)
            print("artefact non écrit : %s" % type(e).__name__)
        if res["causes"]:
            raise RuntimeError("; ".join(res["causes"]))
        return {"generations_lues": res["generations_lues"], "groupes": len(res["groupes"])}
else:
    bertopic_groupes = None


def plan_nomad(a):
    """Ce que --deployer-nomad déploie : aucune machine ; les adresses du maillage, les mêmes pour tout worker."""
    return {"nom": NOM_NOMAD, "pool": a.pool, "file": FILE_NOMAD, "intervalle": INTERVALLE_S, "depot": DEPOT,
            "branche": BRANCHE, "entree": ENTREE_DEPOT, "concurrence": 1, "etiquettes": ETIQUETTES,
            "premiere_cle": "%s-premiere-%s" % (NOM_NOMAD, PREMIERE),
            "variables": {"env": {"EMPIRE_LANGFUSE_URL": a.langfuse, "EMPIRE_GATUS_URL": a.gatus,
                                  "EMPIRE_OLLAMA_URL": a.ollama}}}


def deployer_nomad(a):
    if flow is None:
        raise SystemExit("Prefect introuvable dans ce Python")
    from prefect.deployments import run_deployment
    from prefect.runner.storage import GitRepository
    from prefect.schedules import Interval
    p = plan_nomad(a)
    f = flow.from_source(source=GitRepository(url=p["depot"], branch=p["branche"]), entrypoint=p["entree"])
    ident = f.deploy(name=p["nom"], work_pool_name=p["pool"], work_queue_name=p["file"],
                     schedule=Interval(p["intervalle"], anchor_date=ANCRE),
                     concurrency_limit=p["concurrence"], tags=p["etiquettes"], job_variables=p["variables"],
                     print_next_steps=False, ignore_warnings=True)
    run = run_deployment(name="%s/%s" % (NOM_FLUX, p["nom"]), timeout=0, idempotency_key=p["premiere_cle"])
    print("BERTOPIC_NOMAD %s/%s id=%s pool=%s file=%s toutes les %d s ; premiere=%s etat=%s" % (
        NOM_FLUX, p["nom"], ident, p["pool"], p["file"], p["intervalle"], run.id, run.state_name))


def analyser(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--deployer-nomad", dest="deployer_nomad", action="store_true", required=True)
    ap.add_argument("--pool", required=True)
    ap.add_argument("--langfuse", default=LANGFUSE)
    ap.add_argument("--gatus", default=GATUS)
    ap.add_argument("--ollama", default=OLLAMA)
    return ap.parse_args(argv)


class _FauxModele:
    def fit_transform(self, docs, embeddings=None):
        return [0 if "juge" in d else -1 for d in docs], None

    def get_topic(self, s):
        return [("juge", 1.0)]


def tester():
    ko = []
    if coeurs(8) != 6 or coeurs(None) != 1:
        ko.append("coeurs")
    if texte_entree({"input": [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]}) != "u":
        ko.append("texte")
    r = reglages(3, 4)
    if r["representation_model"] is not None or r["n_components"] != 2 or r["n_jobs"] != 3:
        ko.append("reglages")
    obs = [{"name": "j", "input": "juge %d" % i} for i in range(4)] + [{"name": "x", "input": "autre"}]
    with tempfile.TemporaryDirectory() as d:
        res = executer({"LANGFUSE_PUBLIC_KEY": "p", "LANGFUSE_SECRET_KEY": "s", "EMPIRE_OLLAMA_URL": "http://o"},
                       dossier=d, lire=lambda u, e, t: (200, {"data": obs, "meta": {}}),
                       poster=lambda u, c, t: {"data": [{"embedding": [1.0], "index": i} for i, _ in enumerate(c["input"])]},
                       fabrique=lambda n, c: _FauxModele(), maintenant=0)
        if res["causes"] or [g["n"] for g in res["groupes"]] != [4] or res["isoles"] != 1 \
                or not os.path.isfile(os.path.join(d, "groupes_bertopic.json")):
            ko.append("bout-en-bout:%s" % res["causes"])
    p = plan_nomad(analyser(["--deployer-nomad", "--pool", "eau"]))
    if p["file"] != "tour" or p["variables"]["env"]["EMPIRE_GATUS_URL"] != GATUS:
        ko.append("plan")
    if adresse_ollama({}) != (OLLAMA, None):
        ko.append("ollama")
    print("BERTOPIC_OK" if not ko else "BERTOPIC_KO " + " ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    if not sys.argv[1:]:
        sys.exit(1 if executer(os.environ)["causes"] else 0)
    deployer_nomad(analyser(sys.argv[1:]))
