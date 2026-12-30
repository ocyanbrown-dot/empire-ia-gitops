#!/usr/bin/env python3
"""Canari de Prefect (charte des statuts, condition d) : une exécution vide toutes les 10 minutes sur la file de chaque
machine du pool « eau ». Il prouve de bout en bout que le serveur planifie, que le worker de la machine prend et termine,
et que l'exporteur officiel (PrefectHQ/prometheus-prefect-exporter) compte l'exécution. Prometheus lit le résultat.

Colle seulement : un flux vide et la déclaration officielle Flow.from_source().deploy(schedule=Interval(...)).

Flux témoin du module 348 (Prefect Automations) : temoin-echec échoue exprès toutes les heures ; l'automatisation
temoin-echec-vers-ntfy-canari doit l'annoncer sur un sujet ntfy à part, relu par blackbox_exporter (canari de la garde).

  canari_prefect.py --deployer --pool eau --file tour --dossier ~/empire-ia/prefect-canari
  canari_prefect.py --deployer --temoin --pool eau --file tour --dossier ~/empire-ia/prefect-canari
  canari_prefect.py --tester      essai sans serveur ; imprime CANARI_OK

Canari du cache Prefect (module 329, 19/12) : canari-cache lance deux fois la tâche muscle-canari avec la même entrée
(l'identifiant de son exécution, neuf à chaque fois) ; la 2e doit finir en Cached (cache_policy INPUTS, résultat gardé),
sinon le flux échoue. L'exporteur officiel compte l'état final : Prometheus mesure la part des canari-cache finis.

Reprise (19/12) : le canari porte l'étiquette « reprise » ; un canari coupé par Nomad (worker arrêté, portable sur
batterie) est passé en Crashed puis replanifié par les Prefect Automations « reprise-* » (rôle verite), comme le scan
fuites-depot. C'est la preuve la plus fréquente que la reprise marche. Aucun nouvel essai sur échec (retries=0) : un
canari qui échoue doit se voir. Le témoin n'a pas l'étiquette : il échoue exprès, il ne doit jamais être relancé.

Ancre fixe (29/12) : le rôle redéploie ces flux à chaque passage ansible-pull. Sans anchor_date, Prefect repart de
l'heure du redéploiement : le témoin suivant est repoussé d'une heure, et avec des passages à moins d'une heure
d'écart il ne tourne plus (05:17Z et 07:12Z sautés le 29/12). Avec une ancre fixe, l'horaire ne dépend pas du passage.
"""
import argparse
import os
import sys
from datetime import datetime, timedelta, timezone

NOM_FLUX = "canari"
ENTREE = "canari_prefect.py:canari"
INTERVALLE_S = 600
NOM_TEMOIN = "temoin-echec"
ENTREE_TEMOIN = "canari_prefect.py:temoin_echec"
INTERVALLE_TEMOIN_S = 3600
ETIQUETTES_CANARI = ["reprise"]
NOM_CACHE = "canari-cache"
ENTREE_CACHE = "canari_prefect.py:canari_cache"
INTERVALLE_CACHE_S = 1800
NOM_TACHE_CACHE = "muscle-canari"
# Module 271, reprise (zéro perte, registre ligne 271) : flux à deux tâches, piloté par la sonde canari-reprise-prefect
# (job Nomad, toutes les 6 h). L'étape 1 est persistée (stockage partagé SFTP) ; le flux se coupe EXPRÈS juste après
# elle avec suspend_flow_run (le process sort, état Suspended — pas une alerte) ; la sonde le relance ; au 2e tour
# l'étape 1 revient en Cached (résultat persisté relu, JAMAIS ré-exécutée) puis l'étape finale finit. Aucun horaire
# (la sonde lance), et PAS l'étiquette « reprise » : le mécanisme ici est suspend/resume, pas l'automatisation zombie
# (sinon un run suspendu sans battement 5 min serait passé en Crashed par reprise-sans-battement-vers-crashed).
NOM_REPRISE = "canari-reprise"
ENTREE_REPRISE = "canari_prefect.py:canari_reprise"
NOM_ETAPE_PERSISTEE = "etape-persistee"
NOM_ETAPE_FINALE = "etape-finale"
REPRISE_SUSPEND_TIMEOUT_S = 1800  # un run abandonné par la sonde se termine seul après 30 min (au lieu de fuir)
# Ancres fixes des horaires (minute dans l'heure, UTC) : jamais l'heure du déploiement.
ANCRE = datetime(2026, 1, 1, tzinfo=timezone.utc)
MINUTE_CANARI = 3
MINUTE_CACHE = 7
MINUTE_TEMOIN = 17
# File portable (19/12, Ocyan « je dis oui ») : le worker Docker du portable n'a aucun dossier de flux ; le canari de sa
# file tire son code du dépôt (étape officielle git_clone), comme fuites-depot-nomad. Un chemin C:\ du portable Windows
# faisait planter chaque exécution prise par ce worker (« No such file or directory: '/tmp/…prefect/C:\\…' »).
DEPOT = "https://github.com/ocyanbrown-dot/empire-ia-gitops.git"
BRANCHE = "valide"
CHEMIN_DEPOT = "roles/prefect_worker/files/"

try:
    from prefect import flow, task
except ImportError:  # --tester hors de l'environnement de Prefect
    flow = None

if flow is not None:
    @flow(name=NOM_FLUX, log_prints=False, retries=0)
    def canari():
        return "ok"

    @flow(name=NOM_TEMOIN, log_prints=False, retries=0)
    def temoin_echec():
        raise RuntimeError("échec voulu : témoin des Prefect Automations (module 348)")

    from prefect.cache_policies import INPUTS

    @task(name=NOM_TACHE_CACHE, cache_policy=INPUTS, cache_expiration=timedelta(hours=1), persist_result=True)
    def muscle_canari(cle):
        return "servi:" + cle

    @flow(name=NOM_CACHE, log_prints=False, retries=0)
    def canari_cache():
        from prefect.runtime import flow_run
        cle = str(flow_run.id)
        muscle_canari(cle, return_state=True)
        second = muscle_canari(cle, return_state=True)
        return verdict_cache(second.name)

    @task(name=NOM_ETAPE_PERSISTEE, cache_policy=INPUTS, cache_expiration=timedelta(hours=1), persist_result=True)
    def etape_persistee(cle):
        """Étape déjà finie avant la coupure. Son résultat est persisté dans le stockage partagé SFTP et mis en cache
        sur `cle` (= l'identifiant du run, stable à la reprise) : tout worker qui reprend le run la relit sans la refaire."""
        return "faite:" + cle

    @task(name=NOM_ETAPE_FINALE, persist_result=True)
    def etape_finale(valeur):
        return "finie:" + valeur

    @flow(name=NOM_REPRISE, log_prints=False, retries=0)
    def canari_reprise():
        from prefect import suspend_flow_run
        from prefect.runtime import flow_run
        cle = str(flow_run.id)
        etat1 = etape_persistee(cle, return_state=True)
        if reprise_terminee(etat1.name):
            # Reprise : l'étape 1 revient en Cached (relue de son résultat persisté, JAMAIS ré-exécutée). On finit.
            etape_finale(etat1.result(), return_state=True)
            return "repris"
        # 1re fois : l'étape 1 est fraîche (Completed) et persistée. On se coupe EXPRÈS ici : suspend_flow_run fait
        # sortir le process (état Suspended) ; la sonde canari-reprise-prefect relance ce même run.
        suspend_flow_run(timeout=REPRISE_SUSPEND_TIMEOUT_S)
        # Garde-fou : suspend fait normalement sortir le process ; si jamais on revient ici, on finit quand même.
        etape_finale(etat1.result(), return_state=True)
        return "repris"
else:
    canari = None
    temoin_echec = None
    canari_cache = None
    canari_reprise = None


def verdict_cache(nom_etat):
    """La 2e exécution identique doit sortir du cache (état Cached), sinon le canari échoue et se voit."""
    if nom_etat != "Cached":
        raise RuntimeError("cache Prefect : 2e exécution identique en %s, pas en Cached" % nom_etat)
    return "cache"


def reprise_terminee(nom_etat):
    """Module 271 : vrai quand l'étape 1 revient de son résultat persisté (état Cached) — on est à la reprise, donc on
    finit. Faux la 1re fois (Completed, étape fraîche) — on se coupe alors exprès pour prouver que la reprise la relit
    sans la refaire. Toute autre valeur (Running, Failed…) est aussi « pas la reprise »."""
    return nom_etat == "Cached"


def etiquettes(temoin):
    """Étiquettes Prefect du déploiement : « reprise » pour le canari, aucune pour le témoin (échec voulu)."""
    return [] if temoin else list(ETIQUETTES_CANARI)


def source(dossier, depot):
    """(source, entrée) du canari : le dépôt Git (branche valide) avec --depot, sinon le dossier local."""
    if depot:
        from prefect.runner.storage import GitRepository
        return GitRepository(url=DEPOT, branch=BRANCHE), CHEMIN_DEPOT + ENTREE
    if not os.path.isfile(os.path.join(dossier, "canari_prefect.py")):
        raise SystemExit("canari_prefect.py absent de %s" % dossier)
    return dossier, ENTREE


def ancre(temoin=False, cache=False):
    """Point fixe de l'horaire : le même à chaque déploiement, donc un redéploiement ne repousse aucune exécution."""
    return ANCRE + timedelta(minutes=MINUTE_TEMOIN if temoin else MINUTE_CACHE if cache else MINUTE_CANARI)


def deployer(pool, file, dossier, temoin=False, cache=False, depot=False, reprise=False):
    if flow is None:
        raise SystemExit("Prefect introuvable dans ce Python")
    from prefect.schedules import Interval
    if reprise:
        nom, entree, intervalle = NOM_REPRISE, ENTREE_REPRISE, None
    elif temoin:
        nom, entree, intervalle = NOM_TEMOIN, ENTREE_TEMOIN, INTERVALLE_TEMOIN_S
    elif cache:
        nom, entree, intervalle = NOM_CACHE, ENTREE_CACHE, INTERVALLE_CACHE_S
    else:
        nom, entree, intervalle = NOM_FLUX, ENTREE, INTERVALLE_S
    if depot and (temoin or cache or reprise):
        raise SystemExit("--depot ne sert qu'au canari")
    src, entree_depot = source(dossier, depot)
    entree = entree_depot if depot else entree
    f = flow.from_source(source=src, entrypoint=entree)
    # Module 271 : aucun horaire (la sonde canari-reprise-prefect lance une reprise toutes les 6 h) et aucune étiquette
    # « reprise » (mécanisme suspend/resume, pas l'automatisation zombie). Les autres canaris gardent horaire + étiquette.
    schedule = None if reprise else Interval(intervalle, anchor_date=ancre(temoin, cache))
    tags = [] if reprise else etiquettes(temoin)
    ident = f.deploy(name="%s-%s" % (nom, file), work_pool_name=pool, work_queue_name=file,
                     schedule=schedule, tags=tags, print_next_steps=False, ignore_warnings=True)
    cadence = "sans horaire (lancé par la sonde canari-reprise-prefect)" if reprise else "toutes les %d s" % intervalle
    print("CANARI %s/%s-%s id=%s pool=%s file=%s %s" % (nom, nom, file, ident, pool, file, cadence))


def analyser(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--deployer", action="store_true", required=True)
    ap.add_argument("--temoin", action="store_true")
    ap.add_argument("--cache", action="store_true")
    ap.add_argument("--reprise", action="store_true")
    ap.add_argument("--pool", required=True)
    ap.add_argument("--file", required=True)
    ap.add_argument("--dossier")
    ap.add_argument("--depot", action="store_true")
    a = ap.parse_args(argv)
    if not a.depot and not a.dossier:
        ap.error("--dossier est demandé sans --depot")
    return a


def tester():
    ko = []
    a = analyser(["--deployer", "--pool", "eau", "--file", "tour", "--dossier", "/x"])
    if (a.pool, a.file, a.dossier) != ("eau", "tour", "/x"):
        ko.append("arguments")
    if ENTREE.split(":")[1] != NOM_FLUX or INTERVALLE_S > 900:
        ko.append("entree ou intervalle")
    if ENTREE_TEMOIN.split(":")[1] != NOM_TEMOIN.replace("-", "_") or INTERVALLE_TEMOIN_S > 3600:
        ko.append("témoin : entree ou intervalle")
    if not analyser(["--deployer", "--temoin", "--pool", "eau", "--file", "tour", "--dossier", "/x"]).temoin:
        ko.append("argument témoin")
    if etiquettes(False) != ["reprise"] or etiquettes(True) != []:
        ko.append("étiquettes de reprise")
    if canari is not None and canari.fn() != "ok":
        ko.append("flux")
    if temoin_echec is not None:
        try:
            temoin_echec.fn()
            ko.append("le témoin n'échoue pas")
        except RuntimeError:
            pass
    if ENTREE_CACHE.split(":")[1] != NOM_CACHE.replace("-", "_") or INTERVALLE_CACHE_S > 3600:
        ko.append("cache : entree ou intervalle")
    try:
        verdict_cache("Completed")
        ko.append("le canari du cache accepte un 2e passage hors cache")
    except RuntimeError:
        pass
    if ENTREE_REPRISE.split(":")[1] != NOM_REPRISE.replace("-", "_"):
        ko.append("reprise : entree")
    if not reprise_terminee("Cached") or reprise_terminee("Completed") or reprise_terminee("Running"):
        ko.append("verdict de reprise")
    if not analyser(["--deployer", "--reprise", "--pool", "eau", "--file", "tour", "--dossier", "/x"]).reprise:
        ko.append("argument reprise")
    print("CANARI_OK" if not ko else "CANARI_KO " + " ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    args = analyser(sys.argv[1:])
    dossier = os.path.abspath(os.path.expanduser(args.dossier)) if args.dossier else None
    deployer(args.pool, args.file, dossier, args.temoin, args.cache, args.depot, args.reprise)
