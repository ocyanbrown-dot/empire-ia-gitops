#!/usr/bin/env python3
"""Registre 51 : semantic-router (routeur_semantique.py), flux Prefect cadencé toutes les 15 min sur le pool « eau »,
file « tour ».

Métier (fiche 51, docs/SLO_MODULES.json ; registre : « tri des demandes », 11 % de CPU à déporter du code maison vers
une bibliothèque officielle) : TRIER chaque demande vers la bonne route par le SENS, sans aucun appel de LLM. Un canari
envoie 5 phrases canari de route connue au routeur et compte les bonnes routes ; l'objectif est 100 % (5 sur 5). Colle
seulement, modules officiels :

  - semantic-router (aurelio-labs/semantic-router, 1.6.0) : IndexedRouter(encoder, routes), agrégation « max »
    (la route de l'énoncé le plus proche), top_k 3. Chaque route porte des énoncés d'exemple ; une demande est classée
    sur la route dont un énoncé lui ressemble le plus. Remplace le routeur_semantique.py maison (PIECES_MAISON).
  - Vecteurs de phrases : modèle d'embedding local nomic-embed-text, via la porte LiteLLM d'embeddings (groupe
    embed-router du job porte-litellm, 100.64.0.1:4001/v1), API OpenAI (semantic_router.encoders.OpenAIEncoder). La
    porte répartit sur les embedders de chaque appareil. Un modèle d'embedding n'est pas un LLM : il ne génère aucun
    texte, permis partout (docs/DECISIONS.md [D-23]). AUCUN appel de LLM, ni de la porte GLM/agentgateway (module 27).
  - Prefect (PrefectHQ/prefect) : déploiement sur la file « tour » du pool « eau », code tiré du dépôt Git (branche
    valide), une exécution à la fois, toutes les 15 min, première exécution tout de suite.
  - Gatus : battement externe modules_canari-routeur-semantique (fenêtre morte 35 min > cadence 15 min) poussé VERT
    SEULEMENT si les 5 phrases canari sont classées sur la bonne route ; sinon rouge tout de suite, avec la raison.

Sortie : ~/empire-ia/etat/routeur_semantique.json et .txt (le relevé du tri : chaque phrase, sa route attendue, la route
rendue, bon ou non), et l'artefact Prefect « routeur-semantique » (lisible de toute machine dans Prefect).

Épinglé à la file « tour » : semantic-router n'est installé que dans le Python du worker Prefect de la tour (rôle
prefect_worker, « uv tool install --with semantic-router », prefect_semrouter_ici), installation légère (ni torch ni
sentence-transformers : les vecteurs viennent de la porte d'embeddings). La porte d'embeddings (100.64.0.1:4001) est
jointe par le maillage ; GATUS_TOKEN est déjà dans l'environnement du worker (variable Nomad
nomad/jobs/prefect-worker/linux/prefect, posée par BERTopic). Le déploiement donne au worker EMPIRE_GATUS_URL et
EMBED_URL par ses variables.

  routeur_semantique.py --deployer-nomad --pool eau [--gatus URL --embed URL]
                                                    déploiement Prefect (file tour, toutes les 15 min, 1re tout de suite)
  routeur_semantique.py --tester                    essais sans réseau ni semantic-router ; imprime ROUTEUR_OK
  routeur_semantique.py                             une passe hors Prefect (essai à la main sur la tour)
"""
import argparse
import json
import os
import platform
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import fuites_depot  # noqa: E402  (même dossier : DEPOT et BRANCHE du dépôt Git, déjà en service)

DEPOT = fuites_depot.DEPOT
BRANCHE = fuites_depot.BRANCHE
NOM_FLUX = "routeur-semantique"
NOM_NOMAD = "routeur-semantique-nomad"
# Épinglé à la file « tour » : semantic-router n'est installé que dans le worker Prefect de la tour (prefect_semrouter_ici).
FILE_NOMAD = "tour"
ENTREE_DEPOT = "roles/prefect_worker/files/routeur_semantique.py:routeur_semantique"
INTERVALLE_S = 900  # 15 min (fiche 51 : 5 phrases canari toutes les 15 min)
# Ancre fixe (comme bertopic-groupes et horizon, #755) : sans elle, chaque redéploiement repousse le passage suivant.
ANCRE = datetime(2026, 1, 1, 0, 13, tzinfo=timezone.utc)
ETIQUETTES = ["tri"]
PREMIERE = "1"

EMBED = "http://100.64.0.1:4001/v1"      # porte LiteLLM d'embeddings (embed-router), API OpenAI
MODELE = "nomic-embed-text"
AGG = "max"                              # route de l'énoncé le plus proche (routage classique, robuste : 5/5 au banc)
TOP_K = 3
GATUS = "http://100.64.0.1:8090"
CLE_GATUS = "modules_canari-routeur-semantique"   # groupe modules, nom canari-routeur-semantique (gatus_preuves, 56-modules)
RELAIS = "relais tailscale serve du rôle maillage_serve"

SORTIE = os.path.join(os.path.expanduser("~"), "empire-ia", "etat")
RELEVE = "routeur_semantique"            # routeur_semantique.json et .txt dans le dossier de sortie

# Routes de tri (« tri des demandes ») et leurs énoncés d'exemple. Déterministe, aucun appel de LLM.
ROUTES = {
    "facturation": [
        "je veux payer ma facture",
        "comment régler mon abonnement mensuel",
        "ma carte a été débitée deux fois",
        "je voudrais un remboursement",
        "le montant facturé est incorrect",
        "où télécharger mon reçu de paiement",
    ],
    "support_technique": [
        "l'application plante au démarrage",
        "le logiciel se bloque et se ferme",
        "j'ai un message d'erreur à l'écran",
        "la page reste blanche et ne charge pas",
        "ça ne fonctionne plus depuis la mise à jour",
        "l'appli se fige quand je clique",
    ],
    "compte": [
        "je veux changer mon mot de passe",
        "comment réinitialiser mon mot de passe",
        "mettre à jour mon adresse email",
        "supprimer définitivement mon compte",
        "modifier les informations de mon profil",
        "activer la double authentification",
    ],
    "livraison": [
        "où est mon colis",
        "suivre l'état de ma commande",
        "ma commande n'est pas encore arrivée",
        "quand serai-je livré",
        "changer l'adresse de livraison",
        "le colis est marqué livré mais je n'ai rien reçu",
    ],
}

# Les 5 phrases canari (route connue). AUCUNE n'est un énoncé d'exemple : le routeur doit classer par le sens, pas
# reconnaître une chaîne. 5 sur 5 prouvé au banc (nomic-embed-text, agg=max). Deux phrases sur support_technique
# pour couvrir une route dont un vocabulaire proche (panne vs facture) la rendait fragile sans assez d'énoncés.
CANARIS = [
    ("je dois régler ma facture en retard", "facturation"),
    ("mon logiciel se ferme tout seul au lancement", "support_technique"),
    ("je souhaite réinitialiser mon mot de passe oublié", "compte"),
    ("où en est la livraison de ma commande", "livraison"),
    ("l'application affiche une erreur et ne répond plus", "support_technique"),
]

try:
    from prefect import flow
except ImportError:  # --tester, pytest et essais hors de l'environnement de Prefect
    flow = None


def construire_routeur(env):
    """Construit le routeur réel (semantic-router + porte d'embeddings). Importé ici seulement : le module se charge sans
    la bibliothèque (CI, base, --tester). Rend une fonction classer(phrase) -> nom de route."""
    from semantic_router import IndexedRouter, Route
    from semantic_router.encoders import OpenAIEncoder
    base = (env.get("EMBED_URL") or EMBED).rstrip("/")
    enc = OpenAIEncoder(name=MODELE, openai_base_url=base, openai_api_key="sans-auth")
    routes = [Route(name=nom, utterances=list(enonces)) for nom, enonces in ROUTES.items()]
    routeur = IndexedRouter(encoder=enc, routes=routes, aggregation=AGG, top_k=TOP_K)

    def classer(phrase):
        choix = routeur(phrase)
        return getattr(choix, "name", None)

    return classer


def battre(env, vert, raison, pousser=None):
    """Pousse le battement Gatus modules_canari-routeur-semantique (external-endpoint). Rend une phrase d'état."""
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
    """Écrit etat/routeur_semantique.json et .txt (le relevé du tri). Rend le texte."""
    os.makedirs(dossier, exist_ok=True)
    t = ["ROUTEUR SÉMANTIQUE : %d/%d phrases canari sur la bonne route (écrit %s sur %s)"
         % (res["bons"], res["sur"], res["date"], res["machine"]),
         "  routes : %s ; encodeur %s ; agrégation %s, top_k %d"
         % (", ".join(res["routes"]), MODELE, AGG, TOP_K)]
    for r in res["resultats"]:
        t.append("  [%s] attendu=%-18s rendu=%-18s « %s »"
                 % ("OK " if r["ok"] else "NON", r["attendu"], r["route"], r["phrase"]))
    if res.get("panne"):
        t.append("  PANNE : " + res["panne"])
    t.append("  battement Gatus canari-routeur-semantique : %s" % res.get("battement", "?"))
    for ext, contenu in ((".json", json.dumps(res, ensure_ascii=False, indent=1)), (".txt", "\n".join(t) + "\n")):
        fd, prov = tempfile.mkstemp(dir=dossier, prefix="." + RELEVE)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(contenu)
        os.replace(prov, os.path.join(dossier, RELEVE + ext))
    return "\n".join(t)


def executer(env, dossier=None, classifieur=None, constructeur=None, pousser=None, maintenant=None):
    """Une passe : construit le routeur, classe les 5 phrases canari, compte les bonnes routes, écrit le relevé, bat
    Gatus VERT seulement si 5/5. Rend le relevé (jamais d'exception ; le flux lève sur une panne de construction)."""
    dossier = dossier or SORTIE
    maintenant = time.time() if maintenant is None else maintenant
    res = {"date": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(maintenant)), "machine": platform.node(),
           "routes": list(ROUTES), "sur": len(CANARIS), "bons": 0, "resultats": [], "panne": ""}
    try:
        classer = classifieur or (constructeur or construire_routeur)(env)
    except Exception as e:  # noqa: BLE001 (porte d'embeddings muette ou bibliothèque absente : panne nommée)
        base = (env.get("EMBED_URL") or EMBED)
        res["panne"] = "routeur non construit (%s ; encodeur %s via porte d'embeddings %s)" % (
            type(e).__name__, MODELE, base)
        res["battement"] = battre(env, False, res["panne"], pousser=pousser)
        print(ecrire(res, dossier))
        return res
    bons = 0
    for phrase, attendu in CANARIS:
        try:
            route = classer(phrase)
        except Exception as e:  # noqa: BLE001
            route = "ERREUR:" + type(e).__name__
        ok = route == attendu
        bons += 1 if ok else 0
        res["resultats"].append({"phrase": phrase, "attendu": attendu, "route": route, "ok": ok})
    res["bons"] = bons
    vert = bons == len(CANARIS)
    if vert:
        raison = ""
    else:
        mauvais = [r["phrase"] for r in res["resultats"] if not r["ok"]]
        raison = "%d/%d phrases canari mal routees : %s" % (len(CANARIS) - bons, len(CANARIS), " | ".join(mauvais))
    res["battement"] = battre(env, vert, raison, pousser=pousser)
    print(ecrire(res, dossier))
    return res


if flow is not None:
    @flow(name=NOM_FLUX, log_prints=True, retries=1, retry_delay_seconds=120)
    def routeur_semantique():
        res = executer(os.environ)
        try:
            from prefect.artifacts import create_markdown_artifact
            create_markdown_artifact(key="routeur-semantique", markdown="```\n%s\n```" % open(
                os.path.join(SORTIE, RELEVE + ".txt"), encoding="utf-8").read(),
                description="Tri des demandes par le sens (semantic-router, registre 51)")
        except Exception as e:  # noqa: BLE001 (l'artefact n'est qu'une vue ; le fichier et Gatus font foi)
            print("artefact non écrit : %s" % type(e).__name__)
        # Panne de construction (porte d'embeddings muette) : run en échec, visible dans Prefect. Un mauvais routage
        # (bons < 5) est un run réussi (battement rouge compté par le SLO), pas une panne de la machine.
        if res["panne"]:
            raise RuntimeError(res["panne"])
        return {"bons": res["bons"], "sur": res["sur"]}
else:
    routeur_semantique = None


def plan_nomad(a):
    """Ce que --deployer-nomad déploie : file « tour », adresses données au worker par ses variables."""
    return {"nom": NOM_NOMAD, "pool": a.pool, "file": FILE_NOMAD, "intervalle": INTERVALLE_S, "depot": DEPOT,
            "branche": BRANCHE, "entree": ENTREE_DEPOT, "concurrence": 1, "etiquettes": ETIQUETTES,
            "premiere_cle": "%s-premiere-%s" % (NOM_NOMAD, PREMIERE),
            "variables": {"env": {"EMPIRE_GATUS_URL": a.gatus, "EMBED_URL": a.embed}}}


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
    print("ROUTEUR_NOMAD %s/%s id=%s pool=%s file=%s toutes les %d s ; premiere=%s etat=%s" % (
        NOM_FLUX, p["nom"], ident, p["pool"], p["file"], p["intervalle"], run.id, run.state_name))


def analyser(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--deployer-nomad", dest="deployer_nomad", action="store_true", required=True)
    ap.add_argument("--pool", required=True)
    ap.add_argument("--gatus", default=GATUS)
    ap.add_argument("--embed", default=EMBED)
    return ap.parse_args(argv)


def tester():
    ko = []
    maintenant = 1797681600  # 2026-12-19T12:00:00Z
    attendu = dict(CANARIS)

    # Cohérence du banc de tri : au moins 2 routes, chaque route attendue existe, 5 phrases canari.
    if len(ROUTES) < 2 or len(CANARIS) != 5:
        ko.append("banc")
    if any(att not in ROUTES for _, att in CANARIS):
        ko.append("routes_attendues")

    # Routeur PARFAIT (classe chaque phrase sur sa route attendue) : 5/5, battement VERT, relevé écrit.
    with tempfile.TemporaryDirectory() as d:
        battements = []
        res = executer({"GATUS_TOKEN": "jeton"}, dossier=d, classifieur=lambda p: attendu[p],
                       pousser=lambda u, e: battements.append((u, e)), maintenant=maintenant)
        if res["bons"] != 5 or res["sur"] != 5 or res["panne"]:
            ko.append("parfait:%d" % res["bons"])
        if not os.path.isfile(os.path.join(d, RELEVE + ".json")) or not os.path.isfile(os.path.join(d, RELEVE + ".txt")):
            ko.append("fichiers")
        if not battements or "modules_canari-routeur-semantique/external?" not in battements[-1][0] \
                or "success=true" not in battements[-1][0]:
            ko.append("battement_vert")
        if battements[-1][1]["Authorization"] != "Bearer jeton":
            ko.append("jeton")

    # Un mauvais routage : 4/5, battement ROUGE tout de suite (le SLO compte cette passe en violation).
    with tempfile.TemporaryDirectory() as d:
        battements = []

        def faux(p):
            if p == CANARIS[0][0]:
                return "compte"  # première phrase mal routée
            return attendu[p]

        res = executer({"GATUS_TOKEN": "j"}, dossier=d, classifieur=faux,
                       pousser=lambda u, e: battements.append(u), maintenant=maintenant)
        if res["bons"] != 4 or "success=false" not in battements[-1]:
            ko.append("mauvais:%d" % res["bons"])
        if res["resultats"][0]["ok"] or res["resultats"][0]["route"] != "compte":
            ko.append("releve_mauvais")

    # Panne de construction (porte d'embeddings muette) : 0/5, panne nommée, battement ROUGE.
    with tempfile.TemporaryDirectory() as d:
        battements = []

        def casse(env):
            raise OSError("embeddings injoignables")

        res = executer({"GATUS_TOKEN": "j"}, dossier=d, constructeur=casse,
                       pousser=lambda u, e: battements.append(u), maintenant=maintenant)
        if not res["panne"] or res["bons"] != 0 or "success=false" not in battements[-1]:
            ko.append("panne:%s" % res["panne"])

    # Plan de déploiement : file tour, variables du worker.
    p = plan_nomad(analyser(["--deployer-nomad", "--pool", "eau"]))
    if p["file"] != "tour" or p["nom"] != "routeur-semantique-nomad" or p["intervalle"] != 900:
        ko.append("plan")
    if p["branche"] != "valide" or p["entree"] != ENTREE_DEPOT or p["etiquettes"] != ["tri"]:
        ko.append("plan_git")
    env = p["variables"]["env"]
    if set(env) != {"EMPIRE_GATUS_URL", "EMBED_URL"} or env["EMBED_URL"] != EMBED:
        ko.append("plan_vars")

    print("ROUTEUR_OK" if not ko else "ROUTEUR_KO " + " ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    if not sys.argv[1:]:
        r = executer(os.environ)
        sys.exit(1 if r["panne"] else 0)
    deployer_nomad(analyser(sys.argv[1:]))
