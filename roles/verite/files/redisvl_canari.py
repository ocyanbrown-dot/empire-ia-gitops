#!/usr/bin/env python3
"""Sonde de travail (canari) du module 286 (RedisVL SemanticCache, redis/redis-vl-python) : pousse le battement Gatus
modules_canari-redisvl.

Lancée toutes les 30 min (heure de Toronto) par le job Nomad raw_exec nomad/jobs/canari-redisvl.nomad.hcl, sur la tour,
avec le Python du venv officiel redisvl (roles/outils_utilisateur, {{ redisvl_venv }}). Elle prouve le VRAI métier du
module : « une question de même sens qu'une question déjà posée est servie depuis Redis, SANS appeler le modèle ». Elle
range dans le cache (SemanticCache de RedisVL, moteur de recherche de Redis 8) une question connue avec sa réponse, puis :

  1. revérifie la question EXACTE          -> doit être servie (store + index RediSearch sains, distance ~0) ;
  2. vérifie une REFORMULATION serrée       -> doit être servie la MÊME réponse, distance < SEUIL (le cache PAR LE SENS :
                                               mots différents, même sens -> on évite l'appel au modèle = l'argent) ;
  3. vérifie une question HORS-SUJET        -> ne doit PAS être servie (distance > SEUIL : pas de fausse réponse).

success=true seulement si les trois sont justes ; sinon rouge tout de suite avec la raison. AUCUN appel de modèle, jamais
la porte LLM (agentgateway/GLM) : seul le vecteur de phrases (nomic-embed-text, module 195, porte d'embeddings 4001) et
un Redis à soi (cache éphémère, nomad/jobs/redis-cache.nomad.hcl). Gatus (VPS) lit ce battement, Prometheus le scrape ->
SLO redisvl-travail (slo/redisvl.yaml). 2 h sans battement = rouge (dead-man, fenêtre de la fiche).

Le SEUIL de distance 0.25 est honnête, mesuré sur la porte d'embeddings (nomic-embed-text, 768 dims) : une reformulation
serrée tombe à ~0.05, une reformulation lâche à ~0.21-0.26, un hors-sujet à ~0.43. 0.25 sépare nettement une vraie redite
(marge ~0.20) d'un hors-sujet (marge ~0.18) ; il n'est pas élargi, c'est la cible qui est honnête.

La logique de VÉRIFICATION (verdict_ok) n'utilise que la bibliothèque standard : testable hors ligne, sans redisvl ni
Redis. Le cache (redisvl, qui tire redis/numpy) est importé paresseusement dans analyse(), donc l'import du module ne
dépend d'aucun paquet tiers (le test rouge/vert tourne sans redisvl installé)."""
import json
import os
import re
import sys
import time
import urllib.request

EMBED_URL = "http://100.64.0.1:4001/v1"           # porte d'embeddings (module 195), API OpenAI, sans auth
MODELE = "nomic-embed-text"
SEUIL = 0.25
REDIS_URL = "redis://100.64.0.2:6399"             # redis-cache (nomad/jobs/redis-cache.nomad.hcl), maillage de la tour

# Cas canari déterministe (helpdesk) : une question, sa réponse, une reformulation SERRÉE (même sens), un HORS-SUJET.
QUESTION = "Comment réinitialiser mon mot de passe ?"
REPONSE = "Paramètres > Sécurité > Réinitialiser le mot de passe."
REDITE = "J'ai oublié mon mot de passe, comment le réinitialiser ?"   # mesuré ~0.05 (< SEUIL) : vraie redite
HORS_SUJET = "Quelle est la capitale de l'Australie ?"                 # mesuré ~0.43 (> SEUIL) : sans rapport


def verdict_ok(exact_servi, exact_bonne_reponse, redite_servie, redite_bonne_reponse, redite_distance,
               hors_sujet_servi, seuil=SEUIL):
    """(ok, raison) : vrai seulement si le cache par le sens se comporte juste sur les trois sondes.

    exact servi + bonne réponse       : store et index RediSearch sains (la question exacte revient du cache) ;
    redite servie + bonne réponse + distance < seuil : le cœur du métier (mots différents, même sens -> on sert la même
                                        réponse sans appel de modèle) ;
    hors-sujet NON servi              : correction (une question sans rapport ne doit jamais sortir une fausse réponse).
    Ne dépend d'aucun paquet tiers : prouve la LOGIQUE, testable hors ligne."""
    if not exact_servi:
        return False, "question exacte non servie (store/index KO)"
    if not exact_bonne_reponse:
        return False, "question exacte servie avec une mauvaise reponse"
    if not redite_servie:
        return False, "reformulation non servie (pas de HIT par le sens)"
    if not redite_bonne_reponse:
        return False, "reformulation servie avec une mauvaise reponse"
    try:
        d = float(redite_distance)
    except (TypeError, ValueError):
        return False, "distance de reformulation absente"
    if d >= seuil:
        return False, "distance reformulation %.3f >= seuil %.2f" % (d, seuil)
    if hors_sujet_servi:
        return False, "hors-sujet faux HIT (distance < seuil %.2f)" % seuil
    return True, "redite servie par le sens (distance %.3f < %.2f), hors-sujet rejete : 0 appel de modele" % (d, seuil)


def _nettoie(texte):
    """Raison réduite à des caractères sûrs pour le paramètre error de l'URL Gatus."""
    return re.sub(r"[^A-Za-z0-9.]+", "-", str(texte)).strip("-")[:48] or "echec"


def pousse(gatus_url, cle, token, succes, erreur=""):
    """POST du battement à l'external-endpoint Gatus ; renvoie le code HTTP."""
    if succes:
        q = "success=true"
    else:
        q = "success=false&error=%s" % _nettoie(erreur)
    url = "%s/api/v1/endpoints/%s/external?%s" % (gatus_url.rstrip("/"), cle, q)
    req = urllib.request.Request(url, method="POST", headers={"Authorization": "Bearer %s" % token})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.status


def _embed_lot(embed_url, modele, textes, essais=4):
    """Embeddings d'un lot via la porte d'embeddings (API OpenAI), avec reprises : la porte partagée est parfois lente
    quelques secondes ; sans reprise, SemanticCache.check partirait en timeout."""
    url = embed_url.rstrip("/") + "/embeddings"
    corps = json.dumps({"model": modele, "input": list(textes)}).encode()
    derniere = None
    for i in range(essais):
        try:
            req = urllib.request.Request(url, data=corps, method="POST",
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=45) as r:
                donnees = json.loads(r.read().decode())
            return [row["embedding"] for row in donnees["data"]]
        except Exception as e:  # noqa: BLE001 - reprise sur toute panne réseau/porte
            derniere = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError("embeddings KO apres %d essais: %s" % (essais, derniere))


def analyse(redis_url=REDIS_URL, embed_url=EMBED_URL, modele=MODELE, seuil=SEUIL,
            question=QUESTION, reponse=REPONSE, redite=REDITE, hors_sujet=HORS_SUJET):
    """(ok, raison) : range la question dans le cache par le sens, puis vérifie exact / reformulation / hors-sujet.

    redisvl (qui tire redis et numpy) est importé ICI (paresseux) : grosse dépendance jamais chargée au niveau module, et
    l'échec d'import compte comme sonde rouge, avec la raison. Le cache est vidé avant et après (canari sans état)."""
    from redisvl.extensions.cache.llm import SemanticCache
    from redisvl.utils.vectorize import CustomVectorizer

    def un(texte, **_):
        return _embed_lot(embed_url, modele, [texte])[0]

    def plusieurs(textes, **_):
        return _embed_lot(embed_url, modele, textes)

    vecteur = CustomVectorizer(embed=un, embed_many=plusieurs)
    cache = SemanticCache(name="canari_redisvl", redis_url=redis_url, vectorizer=vecteur, distance_threshold=seuil)
    champs = ["response", "vector_distance"]
    cache.clear()
    try:
        cache.store(prompt=question, response=reponse)
        exact = cache.check(prompt=question, return_fields=champs)
        red = cache.check(prompt=redite, return_fields=champs)
        hors = cache.check(prompt=hors_sujet, return_fields=champs)
    finally:
        try:
            cache.clear()
        except Exception:  # noqa: BLE001
            pass
    exact_servi = bool(exact)
    exact_bon = exact_servi and exact[0].get("response") == reponse
    redite_servie = bool(red)
    redite_bon = redite_servie and red[0].get("response") == reponse
    redite_dist = red[0].get("vector_distance") if red else None
    hors_servi = bool(hors)
    return verdict_ok(exact_servi, exact_bon, redite_servie, redite_bon, redite_dist, hors_servi, seuil)


def main():
    redis_url = os.environ.get("REDIS_URL", REDIS_URL)
    embed_url = os.environ.get("EMBED_URL", EMBED_URL)
    modele = os.environ.get("EMBED_MODELE", MODELE)
    seuil = float(os.environ.get("SEUIL", SEUIL))
    gatus = os.environ.get("GATUS_URL", "http://127.0.0.1:18090")
    cle = os.environ.get("GATUS_CLE", "modules_canari-redisvl")
    token = os.environ.get("GATUS_TOKEN", "")
    try:
        ok, raison = analyse(redis_url, embed_url, modele, seuil)
    except Exception as e:  # noqa: BLE001 - toute panne (import, Redis, embeddings, index) = sonde rouge, avec la raison
        ok, raison = False, "%s-%s" % (type(e).__name__, str(e)[:60])
    print("REDISVL_CANARI %s : %s" % ("OK" if ok else "ECHEC", raison))
    if not token:
        print("GATUS_TOKEN absent : battement non pousse", file=sys.stderr)
        return 0
    try:
        code = pousse(gatus, cle, token, ok, "" if ok else raison)
        print("battement pousse (%s), code HTTP %s" % ("vert" if ok else "rouge", code))
    except Exception as e:  # noqa: BLE001
        print("battement non envoye : %s" % e, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
