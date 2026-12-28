#!/usr/bin/env python3
"""Passage obligé (issue #49, Ocyan 17/12 21:12 UTC) : preuve du travail du proxy LiteLLM, lue hors du proxy.

Ce que la preuve lit, chacun à sa source :
  1. le proxy répond (GET /health/liveliness) et son cache répond (GET /cache/ping) : niveau RÉPOND ;
  2. Langfuse (le Langfuse v4 de la tour, par le tunnel, API Observations v2) : les générations écrites par LiteLLM dans la fenêtre, et parmi
     elles celles servies par le cache (métadonnée cache_hit posée par LiteLLM) = appels de modèle évités ;
  3. Redis (conteneur du cache) : succès et échecs de lecture depuis son démarrage.
Vert (battement Gatus) seulement si le proxy répond ET au moins un appel passé par lui est tracé dans Langfuse dans la
fenêtre. Ocyan 19/12 00:57 ET (« Oui pour LiteLLM », preuve jugée sur le vrai trafic seulement, aucun appel témoin
payé) : aucune génération du tout dans Langfuse dans la fenêtre = rien à juger, ILLISIBLE, jamais rouge ; des générations
sans aucune passée par le proxy = rouge (appels qui contournent le proxy). Langfuse illisible = ILLISIBLE aussi, aucun
battement poussé (charte, règle 3, issue #808). Le relevé est écrit dans etat/passage_oblige.txt.

Usage :
  preuve_passage.py --proxy URL --langfuse URL --redis-tache NOM --sortie FICHIER --gatus URL --cle CLE
  preuve_passage.py --tester    essai sans réseau des règles de jugement ; imprime PREUVE_PASSAGE_OK
Secrets par l'environnement : LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, REDIS_PASSWORD, GATUS_TOKEN.
"""
import argparse
import base64
import datetime as dt
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

FENETRE_H = 1
PAGES_MAX = 10


def lire_json(url, entetes=None, delai=10):
    rq = urllib.request.Request(url, headers=entetes or {})
    with urllib.request.urlopen(rq, timeout=delai) as r:
        return r.status, json.loads(r.read().decode() or "{}")


def meta_de(obs):
    """Métadonnées d'une observation : l'API v2 peut les rendre en texte JSON brut."""
    meta = obs.get("metadata") or {}
    if isinstance(meta, str):
        try:
            meta = json.loads(meta)
        except ValueError:
            return {}
    return meta if isinstance(meta, dict) else {}


CANARI_MODELE = "canari-cache"
PART_MIN = 0.9


def de_litellm(obs):
    """Une génération écrite par le rappel Langfuse de LiteLLM (nom ou métadonnées posés par LiteLLM). Le canari du cache
    (modèle simulé canari-cache, job Nomad canari-cache-litellm) n'est pas un appel d'agent : il n'est jamais compté."""
    if CANARI_MODELE in str(obs.get("model") or "") or CANARI_MODELE in str(meta_de(obs).get("model_group") or ""):
        return False
    nom = str(obs.get("name") or "")
    meta = meta_de(obs)
    return nom.startswith("litellm") or any(str(k).startswith(("litellm", "hidden_params")) for k in meta)


def servie_par_cache(obs):
    v = meta_de(obs).get("cache_hit")
    return v is True or str(v).lower() == "true"


def compter(observations):
    vus = [o for o in observations if de_litellm(o)]
    return len(vus), sum(1 for o in vus if servie_par_cache(o))


def hermes(observations):
    """-> (générations écrites par le plugin Langfuse officiel de Hermes, heure de début de la dernière). Le plugin pose
    la métadonnée « service » = hermes-agent (ou OTEL_SERVICE_NAME) sur chaque observation (README du plugin)."""
    vus = [o for o in observations if str(meta_de(o).get("service", "")).startswith("hermes")]
    heures = sorted(str(o.get("startTime") or o.get("start_time") or "") for o in vus)
    return len(vus), (heures[-1] if heures else None)


def sessions_hermes_heure(chemin, depuis_s):
    """Sessions de Hermes ouvertes depuis depuis_s (epoch), lues en lecture seule dans state.db ; None si illisible.
    Une session = au moins un appel de modèle : c'est le nombre de tours qui auraient dû laisser une trace."""
    import sqlite3
    try:
        c = sqlite3.connect("file:%s?mode=ro" % chemin, uri=True, timeout=10)
        cols = [r[1] for r in c.execute("PRAGMA table_info(sessions)")]
        deb = next((x for x in ("started_at", "created_at", "start_time") if x in cols), None)
        if not deb:
            return None
        n = 0
        for (d,) in c.execute("SELECT %s FROM sessions" % deb):
            try:
                t = float(d) if isinstance(d, (int, float)) else dt.datetime.fromisoformat(str(d)[:19]).timestamp()
            except (TypeError, ValueError):
                continue
            n += t >= depuis_s
        return n
    except Exception:  # noqa: BLE001 (illisible = inconnu, jamais vert)
        return None


def juger_hermes(generations, sessions):
    """Fiche 126 : vert si le plugin a écrit au moins une génération dans l'heure ; ILLISIBLE si Hermes n'a ouvert
    aucune session dans l'heure (rien à tracer) ; rouge sinon, sessions inconnues comprises."""
    if generations >= 1:
        return True, "%d générations de Hermes tracées dans Langfuse dans l'heure" % generations
    if sessions == 0:
        return "ILLISIBLE", "Hermes n'a ouvert aucune session dans l'heure : rien à tracer"
    return False, "%s sessions de Hermes dans l'heure, aucune génération du plugin Langfuse" % (
        "?" if sessions is None else sessions)


def juger(proxy_ok, appels, total=None, hermes=None):
    """-> (état, raison) ; état True (vert), False (rouge) ou "ILLISIBLE" (rien à juger, ou Langfuse pas lu).
    total = toutes les générations tracées dans Langfuse dans la fenêtre (None = Langfuse n'a pas pu être lu).
    hermes = générations du plugin de Hermes dans la fenêtre : le passage obligé (fiche 23) demande qu'au moins PART_MIN
    de ses appels passent par le proxy, pas un seul (19/12 : 66 par le proxy pour 71 générations de Hermes)."""
    if not proxy_ok:
        return False, "le proxy LiteLLM ne répond pas"
    if hermes:
        part = appels / hermes
        etat = part >= PART_MIN
        return etat, "%d appels par le proxy pour %d générations de Hermes dans l'heure (%.0f %%, seuil %.0f %%)" % (
            appels, hermes, 100 * part, 100 * PART_MIN)
    if appels >= 1:
        return True, "%d appels passés par le proxy tracés dans Langfuse dans l'heure" % appels
    if total is None:
        return "ILLISIBLE", "Langfuse illisible : passage par le proxy inconnu"
    if total == 0:
        return "ILLISIBLE", "aucun appel de modèle tracé dans Langfuse dans l'heure : rien à juger (pas d'appel témoin)"
    return False, "%d appels de modèle tracés dans l'heure, aucun passé par le proxy" % total


def langfuse_generations(base, depuis, jusqua=None):
    """Générations de la fenêtre, par l'API officielle Observations v2 de Langfuse (/api/public/v2/observations).
    Langfuse v4 (mode events_only, défaut) répond 404 sur l'ancienne GET /api/public/observations : c'est pourquoi la
    preuve restait « illisible (HTTPError) » (guide officiel « upgrade v3 to v4 », 19/12). Pagination par meta.cursor ;
    une page vide avec un curseur n'est pas la fin."""
    pub, sec = os.environ.get("LANGFUSE_PUBLIC_KEY", ""), os.environ.get("LANGFUSE_SECRET_KEY", "")
    if not (pub and sec):
        raise RuntimeError("clés Langfuse absentes du VPS")
    auth = {"Authorization": "Basic " + base64.b64encode(("%s:%s" % (pub, sec)).encode()).decode()}
    jusqua = jusqua or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    tout, curseur = [], None
    for _ in range(PAGES_MAX):
        q = {"type": "GENERATION", "fromStartTime": depuis, "toStartTime": jusqua, "fields": "core,basic,time,metadata",
             "limit": 1000}
        if curseur:
            q["cursor"] = curseur
        try:
            _, d = lire_json("%s/api/public/v2/observations?%s" % (base.rstrip("/"), urllib.parse.urlencode(q)), auth, 20)
        except urllib.error.HTTPError as x:
            raise RuntimeError("Langfuse HTTP %d sur /api/public/v2/observations" % x.code) from x
        tout += d.get("data") or []
        curseur = (d.get("meta") or {}).get("cursor")
        if not curseur:
            break
    return tout


def conteneur_redis(prefixe):
    """Conteneur du cache : Nomad le nomme <tâche>-<allocation>, un nom neuf à chaque allocation."""
    r = subprocess.run(["docker", "ps", "--filter", "name=^/?%s-" % prefixe, "--format", "{{.Names}}"],
                       capture_output=True, text=True, timeout=20, check=False)
    noms = r.stdout.split()
    if not noms:
        raise RuntimeError("aucun conteneur %s en marche" % prefixe)
    return noms[0]


def redis_stats(conteneur):
    env = dict(os.environ, REDISCLI_AUTH=os.environ.get("REDIS_PASSWORD", ""))
    r = subprocess.run(["docker", "exec", "-e", "REDISCLI_AUTH", conteneur, "redis-cli", "INFO", "stats"],
                       capture_output=True, text=True, timeout=20, env=env, check=False)
    vals = dict(l.split(":", 1) for l in r.stdout.splitlines() if ":" in l)
    return int(vals.get("keyspace_hits", 0)), int(vals.get("keyspace_misses", 0))


def pousser(gatus, cle, vert, raison):
    jeton = os.environ.get("GATUS_TOKEN", "")
    if not (gatus and jeton):
        return "jeton Gatus absent : battement non envoyé"
    q = urllib.parse.urlencode({"success": "true" if vert else "false", "error": raison})
    rq = urllib.request.Request("%s/api/v1/endpoints/%s/external?%s" % (gatus.rstrip("/"), cle, q), method="POST",
                                headers={"Authorization": "Bearer " + jeton})
    try:
        urllib.request.urlopen(rq, timeout=10).read()
        return "battement envoyé"
    except Exception as x:  # noqa: BLE001 (le relevé est écrit même si Gatus ne répond pas)
        return "Gatus injoignable (%s)" % type(x).__name__


def tester():
    obs = [{"name": "litellm-anthropic_messages", "metadata": {"cache_hit": True}},
           {"name": "x", "metadata": {"hidden_params": {}, "cache_hit": "False"}},
           {"name": "canari", "metadata": {}},
           {"name": "trace", "metadata": "texte"}]
    assert compter(obs) == (2, 1), compter(obs)
    assert juger(False, 9)[0] is False
    assert juger(True, 0)[0] == "ILLISIBLE"
    assert juger(True, 3) == (True, "3 appels passés par le proxy tracés dans Langfuse dans l'heure")
    assert juger(True, 0, 0)[0] == "ILLISIBLE" and juger(True, 0, 5)[0] is False and juger(False, 0, 0)[0] is False
    assert juger(True, 66, 137, 71)[0] is True and juger(True, 30, 137, 71)[0] is False
    assert compter([{"name": "litellm-x", "model": "canari-cache", "metadata": {}}]) == (0, 0)
    print("PREUVE_PASSAGE_OK")
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--proxy", default="http://127.0.0.1:4000")
    p.add_argument("--langfuse", default="http://127.0.0.1:13100")
    p.add_argument("--redis-tache", default="porte-redis")
    p.add_argument("--sortie", default="")
    p.add_argument("--gatus", default="")
    p.add_argument("--cle", default="passage_passage-litellm-preuve")
    p.add_argument("--cle-hermes", default="")
    p.add_argument("--hermes-db", default=os.path.expanduser("~/.hermes/state.db"))
    p.add_argument("--tester", action="store_true")
    a = p.parse_args()
    if a.tester:
        return tester()
    maintenant = dt.datetime.now(dt.timezone.utc)
    heure = maintenant.strftime("%d/%m %H:%M UTC")
    lignes = []
    try:
        proxy_ok = lire_json(a.proxy.rstrip("/") + "/health/liveliness", delai=5)[0] == 200
    except Exception:  # noqa: BLE001
        proxy_ok = False
    try:
        cle = {"x-litellm-api-key": "Bearer " + os.environ.get("LITELLM_MASTER_KEY", "")}
        cache_ok = (lire_json(a.proxy.rstrip("/") + "/cache/ping", entetes=cle, delai=10)[1].get("status") == "healthy")
    except Exception:  # noqa: BLE001
        cache_ok = False
    appels = servis = 0
    total = None
    n_hermes, derniere_hermes = 0, None
    langfuse = "lu"
    try:
        depuis = (maintenant - dt.timedelta(hours=FENETRE_H)).strftime("%Y-%m-%dT%H:%M:%SZ")
        generations = langfuse_generations(a.langfuse, depuis)
        total = len(generations)
        appels, servis = compter(generations)
        n_hermes, derniere_hermes = hermes(generations)
    except Exception as x:  # noqa: BLE001
        langfuse = "illisible (%s)" % (str(x)[:80] if isinstance(x, RuntimeError) else type(x).__name__)
    try:
        hits, misses = redis_stats(conteneur_redis(a.redis_tache))
        redis = "%d lectures servies, %d manquées depuis le démarrage de Redis" % (hits, misses)
    except Exception as x:  # noqa: BLE001
        redis = "illisible (%s)" % type(x).__name__
    vert, raison = juger(proxy_ok, appels, total, n_hermes)
    # Charte, règle 3 : une mesure ILLISIBLE n'est jamais un succès. Aucun battement n'est poussé : Gatus le voit manquer.
    envoi = pousser(a.gatus, a.cle, vert, raison) if vert in (True, False) else "illisible : aucun battement poussé"
    sessions = sessions_hermes_heure(a.hermes_db, (maintenant - dt.timedelta(hours=FENETRE_H)).timestamp())
    if total is None:
        vert_h, raison_h = "ILLISIBLE", "Langfuse illisible : traces de Hermes inconnues"
    else:
        vert_h, raison_h = juger_hermes(n_hermes, sessions)
    if not a.cle_hermes:
        envoi_h = "sonde non demandée"
    elif vert_h in (True, False):
        envoi_h = pousser(a.gatus, a.cle_hermes, vert_h, raison_h)
    else:
        envoi_h = "illisible : aucun battement poussé"
    lignes += [
        "# Passage obligé (proxy LiteLLM), relevé du %s. Généré par preuve_passage.py, ne pas écrire à la main." % heure,
        "proxy LiteLLM (%s) : %s" % (a.proxy, "répond" if proxy_ok else "NE RÉPOND PAS"),
        "cache Redis exact : %s ; %s" % ("répond" if cache_ok else "NE RÉPOND PAS", redis),
        "Langfuse (%s) : %s" % (a.langfuse, langfuse),
        "appels passés par le proxy, tracés dans Langfuse (dernière heure) : %d" % appels,
        "dont servis par le cache, appels de modèle évités (dernière heure) : %d" % servis,
        "toutes les générations tracées dans Langfuse (dernière heure) : %s" % ("illisible" if total is None else total),
        "verdict de la preuve : %s (%s, %s)" % ({True: "VERT", False: "ROUGE"}.get(vert, vert), raison, heure),
        "battement Gatus %s : %s" % (a.cle, envoi),
        "générations de Hermes (plugin Langfuse officiel) dans l'heure : %d, dernière : %s ; sessions de Hermes dans "
        "l'heure : %s" % (n_hermes, derniere_hermes or "aucune", "?" if sessions is None else sessions),
        "verdict Hermes vers Langfuse : %s (%s)" % ({True: "VERT", False: "ROUGE"}.get(vert_h, vert_h), raison_h),
        "battement Gatus %s : %s" % (a.cle_hermes or "(aucune)", envoi_h),
    ]
    texte = "\n".join(lignes) + "\n"
    if a.sortie:
        tmp = a.sortie + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(texte)
        os.replace(tmp, a.sortie)
    sys.stdout.write(texte)
    return 0


if __name__ == "__main__":
    sys.exit(main())
