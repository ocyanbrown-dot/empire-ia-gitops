#!/usr/bin/env python3
"""Registre 336 : Horizon (veille IA en direct), flux Prefect cadencé toutes les 4 h sur le pool « eau », file « tour ».

Métier (Ocyan 16/12 19:31 UTC « OKAY. prend le meilleure ») : toutes les 4 h, produire un RÉSUMÉ NEUF de veille IA,
SANS DOUBLON, lisible par Hermes, pour que le système reste au courant des nouveautés (lancements de modèles, versions,
billets des fournisseurs) et puisse proposer des modules candidats au registre. Colle seulement, modules officiels :

  - Collecte : RSSHub (DIYgod/RSSHub, module 337 EN SERVICE, adresse du maillage), routes anonymes et datées (Hacker News :
    /hackernews, /hackernews/best, /hackernews/ask, /hackernews/show) — Hacker News fait remonter l'essentiel des
    nouveautés IA. Les routes sont surchargeables par HORIZON_ROUTES (séparées par des virgules) : toute route RSSHub
    dont chaque élément porte une date <pubDate> convient. (Route /github/trending écartée : jeton requis, sans date.)
  - Doublons : chaque élément porte une CLÉ stable (son <guid>, sinon son <link>). Les clés déjà vues sont gardées dans
    etat/horizon_vus.json (sur la tour, machine fixe du déploiement) ; un élément dont la clé est déjà vue n'est PAS
    recompté « nouveau » et ne repart jamais en traitement (objectif de la fiche : « 0 appel GLM sur un lien déjà vu »).
  - Note : chaque élément NEUF est noté par sa pertinence IA (mots-clés dans le titre) et sa fraîcheur (plus récent,
    plus haut). Code seulement, aucun appel de modèle (ni LLM, ni réseau autre que RSSHub).
  - Résumé : les éléments neufs, du mieux noté au moins bon, sont écrits en etat/horizon_veille.json et .txt (et en
    artefact Prefect « horizon-veille », lisible de toute machine). C'est le résumé de veille livré à Hermes.
  - Gatus : battement externe modules_horizon-veille (fenêtre morte 5 h) poussé VERT SEULEMENT si la passe a écrit son
    résumé avec AU MOINS 1 élément nouveau ; sinon rouge tout de suite, avec la raison (fiche 336, SLO_MODULES.json).

Bornes de ce premier palier (honnêteté, pas de câblage) :
  - Résumé en langage naturel par GLM flash : PRÉVU, pas encore branché. La porte d'appelants (module 27, « liste de
    ghost ») n'autorise pas encore l'appelant « horizon » (service GLM/agentgateway, hors de ce dépôt et hors geste
    autonome) ; le résumé de ce palier est le digest noté ci-dessus. L'enrichissement GLM flash viendra quand Ocyan
    aura ajouté « horizon » à la liste d'appelants de la porte.
  - Source changedetection.io (module 338, billets des fournisseurs) : PRÉVUE. Son jeton d'API est dans un datastore
    lisible par root seul ; ce flux tourne sous godadmin et ne peut pas le lire. À brancher quand le jeton sera exposé
    au compte godadmin (ou via un flux RSS de changedetection). Hacker News suffit à prouver la veille de ce palier.

Adresses : RSSHUB_URL est relue à CHAQUE passe dans secrets/rsshub.env, que Nomad tient à jour à partir du service
« rsshub » (nomadService ; module 337 DÉCOUPLÉ vers le maillage) — le flux suit RSSHub où qu'il soit placé, sans adresse
codée en dur ni passée par le déploiement. L'environnement du worker ne sert qu'en repli : il reste figé à son démarrage
(gabarit en change_mode noop, docs/erreurs_connues/horizon.md). EMPIRE_GATUS_URL (100.64.0.1:8090, le VPS, relais
maillage_serve) est une variable du déploiement ; GATUS_TOKEN est déjà dans l'environnement du worker (variable Nomad
nomad/jobs/prefect-worker/linux/prefect, rôle prefect_worker). Le flux est épinglé à la file « tour » pour son ÉTAT :
etat/horizon_vus.json (mémoire des liens vus) doit rester sur la même machine d'une passe à l'autre.

  horizon_veille.py --deployer-nomad --pool eau [--gatus URL --routes r1,r2]
                                                 déploiement Prefect (file tour, toutes les 4 h, 1re exécution tout de suite)
  horizon_veille.py --tester                     essais sans réseau ; imprime HORIZON_OK
  horizon_veille.py                              une passe hors Prefect (essai à la main sur la tour)
"""
import argparse
import html
import json
import os
import platform
import re
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import fuites_depot  # noqa: E402  (même dossier : DEPOT et BRANCHE du dépôt Git, déjà en service)

DEPOT = fuites_depot.DEPOT
BRANCHE = fuites_depot.BRANCHE
NOM_FLUX = "horizon"
NOM_NOMAD = "horizon-nomad"
# Épinglé à la file « tour » pour l'ÉTAT seulement : la mémoire des liens vus (etat/horizon_vus.json) doit rester sur la
# même machine. RSSHub, lui, est découplé vers le maillage (fichier tenu à jour par Nomad, service « rsshub »).
FILE_NOMAD = "tour"
ENTREE_DEPOT = "roles/prefect_worker/files/horizon_veille.py:horizon_veille"
INTERVALLE_S = 14400  # 4 h
# Ancre fixe (comme bertopic-groupes, #755) : sans elle, chaque redéploiement du rôle repousse le passage suivant.
ANCRE = datetime(2026, 1, 1, 0, 19, tzinfo=timezone.utc)
ETIQUETTES = ["veille"]
PREMIERE = "1"

# Défaut de DERNIER RECOURS (essai manuel sur la machine de RSSHub) : en service, l'adresse vient du service Nomad
# « rsshub » (nomadService), voir adresse_rsshub.
RSSHUB = "http://127.0.0.1:1200"
FICHIER_RSSHUB = "rsshub.env"         # secrets/rsshub.env du job prefect-worker (groupe linux), réécrit par Nomad
ROUTES = ["/hackernews", "/hackernews/best", "/hackernews/ask", "/hackernews/show"]
GATUS = "http://100.64.0.1:8090"
CLE_GATUS = "modules_horizon-veille"   # groupe modules, nom horizon-veille (rôle gatus_preuves, 56-modules)
RELAIS = "relais tailscale serve du rôle maillage_serve"

SORTIE = os.path.join(os.path.expanduser("~"), "empire-ia", "etat")
DIGEST = "horizon_veille"              # horizon_veille.json et .txt dans le dossier de sortie
VUS = "horizon_vus.json"              # mémoire des clés déjà vues (liens), sur la tour
VUS_MAX = 5000                        # mémoire bornée : on garde les dernières VUS_MAX clés vues
DIGEST_MAX = 40                       # au plus DIGEST_MAX éléments neufs dans le résumé écrit
FENETRE_H = 72                        # on ne garde que les éléments datés de moins de FENETRE_H (bruit borné)

# Mots-clés de pertinence IA (dans le titre, sans accents, minuscules). La veille vise les nouveautés IA.
MOTS_IA = ["ai", "a.i", "llm", "llms", "gpt", "chatgpt", "claude", "anthropic", "openai", "gemini", "llama", "mistral",
           "qwen", "deepseek", "grok", "model", "models", "modele", "agent", "agents", "agentic", "rag", "transformer",
           "diffusion", "inference", "fine-tune", "finetune", "embedding", "embeddings", "neural", "gpu", "cuda",
           "machine learning", "deep learning", "hugging face", "huggingface", "ollama", "vllm", "prompt", "tokens",
           "multimodal", "reasoning", "benchmark", "open source model", "open-weight", "open weights"]

ESSAIS = 2
DELAIS_S = [30, 120]

try:
    from prefect import flow, task
    from prefect.cache_policies import NO_CACHE
except ImportError:  # --tester et essais hors de l'environnement de Prefect
    flow = None
    task = None


def _norm(texte):
    """Minuscule, sans accents, ponctuation réduite à une espace : comparaison robuste et déterministe."""
    import unicodedata
    s = unicodedata.normalize("NFKD", str(texte)).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-z0-9]+", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def adresse_rsshub(env):
    """Adresse de RSSHub : secrets/rsshub.env (tenu à jour par Nomad), sinon l'environnement du worker, sinon le défaut.
    L'environnement seul ne suffit pas : il garde l'adresse du démarrage du worker, même si RSSHub a déménagé depuis.
    Deux copies annoncées pendant un déplacement sont collées sur la même ligne : la dernière est prise."""
    dossier = env.get("NOMAD_SECRETS_DIR")
    if dossier:
        try:
            with open(os.path.join(dossier, FICHIER_RSSHUB), encoding="utf-8") as f:
                trouvees = re.findall(r"RSSHUB_URL=(http://.+?)(?=RSSHUB_URL=|\s|$)", f.read())
            if trouvees:
                return trouvees[-1].rstrip("/")
        except OSError as e:
            print("%s illisible (%s) : adresse de RSSHub prise dans l'environnement" % (FICHIER_RSSHUB, type(e).__name__))
    return (env.get("RSSHUB_URL") or RSSHUB).rstrip("/")


def fetch(url, delai=25):
    """GET brut d'une route RSSHub ; rend les octets. Lève en cas d'échec réseau (capté par collecter)."""
    rq = urllib.request.Request(url, headers={"User-Agent": "horizon-veille/1 (empire-ia)"})
    with urllib.request.urlopen(rq, timeout=delai) as r:
        return r.read()


def _balise(bloc, nom):
    """Contenu d'une balise RSS simple (title, link, guid, pubDate), CDATA et entités HTML gérés ; '' si absente."""
    m = re.search(r"<%s[^>]*>(.*?)</%s>" % (nom, nom), bloc, re.S | re.I)
    if not m:
        return ""
    v = m.group(1).strip()
    mc = re.search(r"<!\[CDATA\[(.*?)\]\]>", v, re.S)
    if mc:
        v = mc.group(1).strip()
    return html.unescape(v).strip()


def _epoch(pubdate):
    """<pubDate> RFC822 -> epoch (float) ou None."""
    if not pubdate:
        return None
    try:
        d = parsedate_to_datetime(pubdate)
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.timestamp()
    except (TypeError, ValueError, IndexError):
        return None


def parse_items(octets, source):
    """-> liste d'éléments {cle, titre, lien, date (epoch|None), source}. Un élément sans titre ni lien est ignoré."""
    try:
        xml = octets.decode("utf-8", "replace")
    except AttributeError:
        xml = str(octets)
    items = []
    for bloc in re.findall(r"<item\b.*?</item>", xml, re.S | re.I):
        titre = _balise(bloc, "title")
        lien = _balise(bloc, "link")
        guid = _balise(bloc, "guid")
        cle = (guid or lien).strip()
        if not cle or not (titre or lien):
            continue
        items.append({"cle": cle, "titre": titre, "lien": lien or guid, "date": _epoch(_balise(bloc, "pubDate")),
                      "source": source})
    return items


def score(item, maintenant):
    """(note, mots) : pertinence IA (mots-clés du titre) + fraîcheur (0..1 sur 24 h). Déterministe, sans réseau."""
    t = " " + _norm(item.get("titre")) + " "
    mots = sorted({m for m in MOTS_IA if (" " + _norm(m) + " ") in t})
    frais = 0.0
    if item.get("date"):
        age_h = max(0.0, (maintenant - item["date"]) / 3600.0)
        frais = max(0.0, (24.0 - age_h) / 24.0)
    return round(2.0 * len(mots) + frais, 3), mots


def collecter(env, routes, base, maintenant, lecteur=None):
    """-> (elements, causes). Lit chaque route RSSHub, fusionne, dédoublonne DANS la passe (clé), garde les datés récents.
    Une route en échec ou vide donne une cause (non fatale si d'autres routes rapportent)."""
    lecteur = lecteur or fetch
    base = base.rstrip("/")
    vus_passe, elements, causes = set(), [], []
    for route in routes:
        url = base + route
        try:
            octets = lecteur(url)
        except Exception as e:  # noqa: BLE001 (réseau : cause nommée, les autres routes continuent)
            causes.append("route %s injoignable (%s ; RSSHub %s, module 337)" % (route, type(e).__name__, base))
            continue
        trouves = parse_items(octets, route)
        if not trouves:
            causes.append("route %s : aucun élément lisible" % route)
            continue
        for it in trouves:
            if it["cle"] in vus_passe:
                continue
            if it.get("date") is not None and (maintenant - it["date"]) > FENETRE_H * 3600:
                continue  # trop vieux : hors de la fenêtre de veille
            vus_passe.add(it["cle"])
            elements.append(it)
    return elements, causes


def charger_vus(chemin):
    """Ensemble des clés déjà vues (etat/horizon_vus.json) ; absent ou abîmé = vide."""
    try:
        with open(chemin, encoding="utf-8") as f:
            d = json.load(f)
        return list(d.get("vus") or [])
    except (OSError, ValueError, AttributeError):
        return []


def ecrire_vus(chemin, anciennes, nouvelles_cles):
    """Ajoute les clés de la passe, garde les VUS_MAX dernières (mémoire bornée). Écriture atomique."""
    ordre = [c for c in anciennes if c not in set(nouvelles_cles)] + list(nouvelles_cles)
    ordre = ordre[-VUS_MAX:]
    os.makedirs(os.path.dirname(chemin) or ".", exist_ok=True)
    fd, prov = tempfile.mkstemp(dir=os.path.dirname(chemin) or ".", prefix=".horizon_vus")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"vus": ordre}, f, ensure_ascii=False)
    os.replace(prov, chemin)
    return ordre


def battre(env, vert, raison, pousser=None):
    """Pousse le battement Gatus modules_horizon-veille (external-endpoint). Rend une phrase d'état (jamais d'exception)."""
    jeton = env.get("GATUS_TOKEN", "")
    if not jeton:
        return "jeton Gatus absent de l'environnement : battement non envoyé"
    gatus = (env.get("EMPIRE_GATUS_URL") or GATUS).rstrip("/")
    q = urllib.parse.urlencode({"success": "true" if vert else "false", "error": raison[:200]})
    url = "%s/api/v1/endpoints/%s/external?%s" % (gatus, CLE_GATUS, q)
    try:
        (pousser or _pousser)(url, {"Authorization": "Bearer " + jeton})
        return "envoyé (%s)" % ("vert" if vert else "rouge")
    except Exception as e:  # noqa: BLE001 (le relevé est écrit même si Gatus ne répond pas)
        return "Gatus injoignable sur %s depuis %s (%s ; %s, port 8090 du VPS)" % (
            gatus, platform.node(), type(e).__name__, RELAIS)


def _pousser(url, entetes):
    urllib.request.urlopen(urllib.request.Request(url, method="POST", headers=entetes), timeout=10).read()


def ecrire(res, dossier):
    """Écrit etat/horizon_veille.json et .txt (le résumé de veille livré à Hermes). Rend le texte."""
    os.makedirs(dossier, exist_ok=True)
    t = ["HORIZON : veille IA, %d élément(s) nouveau(x) sur %d lu(s) (écrit %s sur %s)"
         % (res["nouveaux"], res["lus"], res["date"], res["machine"]),
         "  RSSHub : %s" % res.get("rsshub", "?"),
         "  routes : %s" % ", ".join(res["routes"])]
    for it in res["items"][:15]:
        quand = time.strftime("%Y-%m-%d %H:%M", time.localtime(it["date"])) if it.get("date") else "(sans date)"
        t.append("  [%5.1f] %s  %s  (%s, %s)" % (it["note"], (it["titre"] or it["lien"])[:90], it["lien"][:80],
                                                 quand, it["source"]))
    if res["nouveaux"] == 0:
        t.append("  aucun élément nouveau cette passe")
    for c in res["causes"]:
        t.append("  NOTE : " + c)
    t.append("  battement Gatus horizon-veille : %s" % res.get("battement", "?"))
    for ext, contenu in ((".json", json.dumps(res, ensure_ascii=False, indent=1)), (".txt", "\n".join(t) + "\n")):
        fd, prov = tempfile.mkstemp(dir=dossier, prefix="." + DIGEST)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(contenu)
        os.replace(prov, os.path.join(dossier, DIGEST + ext))
    return "\n".join(t)


def executer(env, dossier=None, lecteur=None, pousser=None, maintenant=None, routes=None):
    """Une passe complète : collecte, dédoublonnage vs mémoire, note, résumé, battement. Rend le relevé (jamais d'exception)."""
    dossier = dossier or SORTIE
    maintenant = time.time() if maintenant is None else maintenant
    base = adresse_rsshub(env)
    routes = routes or [r for r in (env.get("HORIZON_ROUTES", "").split(",")) if r.strip()] or ROUTES
    machine = platform.node()
    res = {"date": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(maintenant)), "machine": machine, "rsshub": base,
           "routes": routes, "lus": 0, "nouveaux": 0, "items": [], "causes": []}
    elements, causes = collecter(env, routes, base, maintenant, lecteur=lecteur)
    res["causes"] = causes
    res["lus"] = len(elements)
    chemin_vus = os.path.join(dossier, VUS)
    anciennes = charger_vus(chemin_vus)
    vus = set(anciennes)
    neufs = [it for it in elements if it["cle"] not in vus]
    for it in neufs:
        it["note"], it["mots"] = score(it, maintenant)
    neufs.sort(key=lambda it: (-it["note"], -(it.get("date") or 0)))
    res["items"] = neufs[:DIGEST_MAX]
    res["nouveaux"] = len(neufs)
    # Mémoire : on marque TOUTES les clés lues cette passe (neuves ou non) pour ne jamais les recompter.
    ecrire_vus(chemin_vus, anciennes, [it["cle"] for it in elements])
    vert = res["nouveaux"] >= 1
    if vert:
        raison = ""
    elif elements:
        raison = "aucun element nouveau cette passe (%d lus, tous deja vus)" % len(elements)
    else:
        raison = (causes[0] if causes else "aucun element collecte")[:200]
    res["battement"] = battre(env, vert, raison, pousser=pousser)
    print(ecrire(res, dossier))
    return res


if flow is not None:
    @flow(name=NOM_FLUX, log_prints=True, retries=1, retry_delay_seconds=300)
    def horizon_veille():
        res = executer(os.environ)
        try:
            from prefect.artifacts import create_markdown_artifact
            create_markdown_artifact(key="horizon-veille", markdown="```\n%s\n```" % open(
                os.path.join(SORTIE, DIGEST + ".txt"), encoding="utf-8").read(),
                description="Veille IA en direct (Horizon, registre 336)")
        except Exception as e:  # noqa: BLE001 (l'artefact n'est qu'une vue ; le fichier et Gatus font foi)
            print("artefact non écrit : %s" % type(e).__name__)
        # Panne totale de collecte (toutes les routes muettes) : run en échec, visible dans Prefect. Une passe qui lit
        # des éléments mais 0 nouveau est un run réussi (battement rouge compté par le SLO), pas une panne.
        if res["lus"] == 0 and res["causes"]:
            raise RuntimeError("; ".join(res["causes"]))
        return {"lus": res["lus"], "nouveaux": res["nouveaux"]}

    @task(name="horizon-passe", cache_policy=NO_CACHE, persist_result=False)
    def _passe():  # réservé à une évolution multi-étapes ; la passe tient dans le flux pour l'instant
        return executer(os.environ)
else:
    horizon_veille = None


def plan_nomad(a):
    """Ce que --deployer-nomad déploie : file « tour ». RSSHUB_URL n'est PAS une variable du déploiement : elle vient du
    job du worker (service Nomad « rsshub », nomadService), pour que le flux suive RSSHub où qu'il soit."""
    return {"nom": NOM_NOMAD, "pool": a.pool, "file": FILE_NOMAD, "intervalle": INTERVALLE_S, "depot": DEPOT,
            "branche": BRANCHE, "entree": ENTREE_DEPOT, "concurrence": 1, "etiquettes": ETIQUETTES,
            "premiere_cle": "%s-premiere-%s" % (NOM_NOMAD, PREMIERE),
            "variables": {"env": {"EMPIRE_GATUS_URL": a.gatus, "HORIZON_ROUTES": a.routes}}}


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
    print("HORIZON_NOMAD %s/%s id=%s pool=%s file=%s toutes les %d s ; premiere=%s etat=%s" % (
        NOM_FLUX, p["nom"], ident, p["pool"], p["file"], p["intervalle"], run.id, run.state_name))


def analyser(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--deployer-nomad", dest="deployer_nomad", action="store_true", required=True)
    ap.add_argument("--pool", required=True)
    ap.add_argument("--gatus", default=GATUS)
    ap.add_argument("--routes", default=",".join(ROUTES))
    return ap.parse_args(argv)


def _rss(items):
    """Petit flux RSS pour les essais (sans réseau)."""
    corps = "".join(
        "<item><title>%s</title><link>%s</link><guid>%s</guid><pubDate>%s</pubDate></item>"
        % (html.escape(t), li, g, pd) for t, li, g, pd in items)
    return ("<rss><channel>%s</channel></rss>" % corps).encode("utf-8")


def tester():
    ko = []
    maintenant = 1797681600  # 2026-12-19T12:00:00Z
    recent = "Sat, 19 Dec 2026 11:30:00 GMT"
    items = [("New open-weight LLM beats GPT on reasoning", "https://x/1", "g1", recent),
             ("A beaver dam story", "https://x/2", "g2", recent),
             ("Anthropic releases a new Claude model", "https://x/3", "g3", recent)]

    # Note : l'IA passe devant le castor.
    n_ia, _ = score({"titre": items[0][0], "date": maintenant}, maintenant)
    n_castor, _ = score({"titre": items[1][0], "date": maintenant}, maintenant)
    if not n_ia > n_castor:
        ko.append("note_ia_devant")

    battements = []

    def lecteur_ok(url):
        return _rss(items)

    def pousser(url, entetes):
        battements.append(url)

    with tempfile.TemporaryDirectory() as d:
        env = {"GATUS_TOKEN": "jeton"}
        res = executer(env, dossier=d, lecteur=lecteur_ok, pousser=pousser, maintenant=maintenant,
                       routes=["/hackernews"])
        if res["nouveaux"] != 3 or res["lus"] != 3 or res["causes"]:
            ko.append("passe1:%s" % res["causes"])
        if not res["items"] or "LLM" not in res["items"][0]["titre"]:
            ko.append("tri_ia_en_tete")
        if not os.path.isfile(os.path.join(d, DIGEST + ".json")) or not os.path.isfile(os.path.join(d, DIGEST + ".txt")):
            ko.append("fichiers")
        if not battements or "modules_horizon-veille/external?" not in battements[-1] or "success=true" not in battements[-1]:
            ko.append("battement_vert")
        # 2e passe, mêmes éléments : 0 nouveau (mémoire des vus), battement rouge.
        res2 = executer(env, dossier=d, lecteur=lecteur_ok, pousser=pousser, maintenant=maintenant + 60,
                        routes=["/hackernews"])
        if res2["nouveaux"] != 0 or "success=false" not in battements[-1]:
            ko.append("passe2_zero_nouveau:%d" % res2["nouveaux"])

    # Doublon DANS une passe : la même clé lue deux fois ne compte qu'une.
    with tempfile.TemporaryDirectory() as d:
        deux = items[:1] + items[:1]  # même guid g1 deux fois
        res = executer({"GATUS_TOKEN": "j"}, dossier=d, lecteur=lambda u: _rss(deux), pousser=lambda u, e: None,
                       maintenant=maintenant, routes=["/hackernews"])
        if res["nouveaux"] != 1:
            ko.append("doublon_passe:%d" % res["nouveaux"])

    # Une route en échec donne une cause, mais les éléments d'une route qui marche sont gardés.
    with tempfile.TemporaryDirectory() as d:
        def mixte(url):
            if url.endswith("/ask"):
                raise OSError("refused")
            return _rss(items)
        res = executer({"GATUS_TOKEN": "j"}, dossier=d, lecteur=mixte, pousser=lambda u, e: None,
                       maintenant=maintenant, routes=["/hackernews", "/ask"])
        if res["nouveaux"] != 3 or not any("/ask" in c for c in res["causes"]):
            ko.append("route_mixte:%s" % res["causes"])

    # Plan de déploiement : file tour, variables du worker.
    p = plan_nomad(analyser(["--deployer-nomad", "--pool", "eau"]))
    if p["file"] != "tour" or p["nom"] != "horizon-nomad" or p["intervalle"] != 14400:
        ko.append("plan")
    if p["branche"] != "valide" or p["entree"] != ENTREE_DEPOT:
        ko.append("plan_git")
    env = p["variables"]["env"]
    if set(env) != {"EMPIRE_GATUS_URL", "HORIZON_ROUTES"}:
        ko.append("plan_vars")

    print("HORIZON_OK" if not ko else "HORIZON_KO " + " ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    if not sys.argv[1:]:
        r = executer(os.environ)
        sys.exit(1 if r["lus"] == 0 and r["causes"] else 0)
    deployer_nomad(analyser(sys.argv[1:]))
