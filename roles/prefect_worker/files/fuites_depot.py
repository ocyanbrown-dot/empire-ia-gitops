#!/usr/bin/env python3
"""Recherche de secrets dans l'historique du dépôt public empire-ia-gitops (eau, coordination 18/12 17:19Z).

Colle seulement : TruffleHog (trufflesecurity/trufflehog) fait la recherche et la vérification ; Prefect
(PrefectHQ/prefect) planifie toutes les heures sur la file « portable » du pool « eau », pour que ce calcul tourne sur le
portable et pas sur le VPS. Comble le TROU de porte-sentinelle (docs/PIECES_MAISON.md) pour le dépôt public. Le
résultat ne garde jamais la valeur d'un secret : détecteur, fichier, commit, ligne. Un secret vérifié fait échouer
l'exécution (visible dans Prefect et compté par l'exporteur officiel).

  fuites_depot.py --deployer --pool eau --file portable --dossier C:\\empire-ia\\prefect\\secrets \\
                   --trufflehog C:\\empire-ia\\outils\\trufflehog\\trufflehog.exe --git-dossier C:\\empire-ia\\outils\\mingit\\cmd
  fuites_depot.py --deployer-nomad --pool eau
                déploiement sans machine imposée ([R-18], coordination 18/12 22:46Z) : code tiré du dépôt Git (branche
                valide), file « nomad » écoutée par les workers que Nomad pose (job prefect-worker, VPS exclu par son
                plafond de 30 %), une fois par jour, une seule exécution à la fois ; la première est lancée tout de suite
  fuites_depot.py --tester      essai sans serveur ; imprime SECRETS_OK

TruffleHog est borné à 85 % des cœurs de la machine qui l'exécute (--concurrency) : plafond d'Ocyan pour la tour et le
portable (18/12 19:23Z, « Charge-le à 85% maximum » 22:46Z) ; raw_exec de Nomad ne plafonne pas le CPU sous Windows.

Reprise (19/12, coordination 01:49Z) : une exécution coupée par Nomad (worker arrêté, allocation déplacée, portable sur
batterie) reprend après sa dernière étape finie, pas depuis zéro. Fonctions officielles de Prefect 3 seulement :
  - deux tâches : « scanner-trufflehog » (le long calcul) puis « juger » (échec si un secret est vérifié) ;
  - le résultat du scan est persisté (persist_result, sérialiseur json) avec la politique de cache officielle
    INPUTS + TASK_SOURCE + RUN_ID : la même exécution relancée (reprise d'un Crashed, nouvel essai du flux) retrouve
    le scan déjà fini et saute l'étape ; une autre exécution (scan de l'heure suivante, du lendemain) refait le scan.
    RUN_ID est voulu : sans lui, le scan horaire du portable et le scan quotidien partageraient le même résultat ;
  - stockage des résultats lisible par toutes les machines : bloc officiel RemoteFileSystem de Prefect sur sftp
    (fsspec + paramiko) vers le dossier des résultats de la tour (compte prefect-resultats enfermé par sshd dans
    /srv/prefect-resultats, vu comme /resultats), clé SSH donnée par Nomad au worker (variable Nomad
    nomad/jobs/prefect-worker, donnée au worker dans son environnement). Prefect n'accepte qu'un bloc enregistré : un bloc
    « resultats-<machine> » par machine, même dossier pour toutes. Sans clé ou tour injoignable : stockage local de
    la machine, la reprise ne marche alors que sur la même machine (dit dans le journal de l'exécution) ;
  - nouveaux essais : la tâche de scan (2, après 1 puis 5 min) et le flux (1, après 5 min) ;
  - les déploiements portent l'étiquette « reprise » : les Prefect Automations « reprise-* » (rôle verite) passent en
    Crashed une exécution sans battement de cœur depuis 5 min, puis la replanifient (2 fois au plus).
"""
import argparse
import base64
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

DEPOT = "https://github.com/ocyanbrown-dot/empire-ia-gitops.git"
NOM_FLUX = "fuites-depot"
ENTREE = "fuites_depot.py:fuites_depot"
INTERVALLE_S = 3600
DELAI_S = 1200
PART_CPU = 0.85
NOM_NOMAD = "fuites-depot-nomad"
FILE_NOMAD = "nomad"
INTERVALLE_NOMAD_S = 86400
# Ancre fixe (29/12) : sans elle, chaque redéploiement du rôle repousse le passage suivant (#755).
ANCRE = datetime(2026, 1, 1, 10, 47, tzinfo=timezone.utc)
BRANCHE = "valide"
ENTREE_DEPOT = "roles/prefect_worker/files/fuites_depot.py:fuites_depot"
# Changée quand une nouvelle première exécution doit être lancée (clé d'idempotence de Prefect).
PREMIERE = "1"
# Reprise : étiquette lue par les Prefect Automations « reprise-* » (rôle verite, automations_prefect.py).
ETIQUETTES = ["reprise"]
NOM_ETAPE_SCAN = "scanner-trufflehog"
ESSAIS_SCAN = 2
DELAIS_SCAN_S = [60, 300]
ESSAIS_FLUX = 1
DELAI_FLUX_S = 300
# Un scan gardé plus de 6 h n'est plus repris : l'exécution replanifiée si tard refait le scan.
GARDE_SCAN_S = 6 * 3600
# Stockage partagé des résultats (dossier de la tour, sftp par le maillage). Valeurs par défaut ; le job Nomad
# prefect-worker les donne aussi dans l'environnement du worker (EMPIRE_RESULTATS_*). Compte système enfermé par sshd
# (ChrootDirectory /srv/prefect-resultats, ForceCommand internal-sftp) : /resultats est le chemin vu dans l'enfermement,
# la clé n'ouvre aucun fichier de godadmin.
RESULTATS_HOTE = "100.64.0.2"
RESULTATS_DOSSIER = "/resultats"
RESULTATS_UTILISATEUR = "prefect-resultats"
CLE_RESULTATS = "prefect_resultats"

try:
    from prefect import flow, task
    from prefect.cache_policies import INPUTS, NO_CACHE, RUN_ID, TASK_SOURCE
except ImportError:  # --tester hors de l'environnement de Prefect
    flow = None
    task = None


def concurrence(coeurs):
    """Fils de TruffleHog : 85 % des cœurs, au moins un."""
    return max(1, int(math.floor((coeurs or 1) * PART_CPU)))


def commande(binaire, depot=DEPOT):
    return [binaire, "git", depot, "--json", "--no-update", "--results=verified,unknown",
            "--concurrency=%d" % concurrence(os.cpu_count())]


def lire_resultats(texte):
    """Une ligne JSON par trouvaille de TruffleHog. Seuls détecteur, vérifié, fichier, commit et ligne sont gardés."""
    res = []
    for ligne in texte.splitlines():
        try:
            d = json.loads(ligne)
        except ValueError:
            continue
        if not isinstance(d, dict) or "DetectorName" not in d:
            continue
        git = ((d.get("SourceMetadata") or {}).get("Data") or {}).get("Git") or {}
        res.append({"detecteur": d["DetectorName"], "verifie": bool(d.get("Verified")), "fichier": git.get("file"),
                    "commit": (git.get("commit") or "")[:8], "ligne": git.get("line")})
    return res


def environnement(base, git_dossier):
    """TruffleHog clone avec git ; sur le portable, git est MinGit posé par GitOps, mis devant dans le PATH."""
    env = dict(base)
    if git_dossier:
        env["PATH"] = git_dossier + os.pathsep + env.get("PATH", "")
    return env


def binaire_trufflehog(env):
    for c in (env.get("EMPIRE_TRUFFLEHOG"), shutil.which("trufflehog"),
              os.path.join(os.path.expanduser("~"), ".local", "bin", "trufflehog")):
        if c and os.path.isfile(c):
            return c
    raise RuntimeError("TruffleHog introuvable (EMPIRE_TRUFFLEHOG, PATH, ~/.local/bin)")


def cle_resultats(env, dossier=None):
    """Chemin de la clé SSH du stockage partagé, écrite en 0600 dans le profil du compte qui lance le flux, ou None.

    La clé arrive par l'environnement du worker (EMPIRE_RESULTATS_CLE_B64, gabarit du job Nomad prefect-worker, tiré
    de la variable Nomad) ; absente tant que la variable n'existe pas (le gabarit ne bloque jamais le worker). Chemin
    fixe par machine : le bloc de stockage de la machine ne change pas d'une exécution à l'autre."""
    b64 = (env.get("EMPIRE_RESULTATS_CLE_B64") or "").strip()
    if not b64:
        return None
    try:
        cle = base64.b64decode(b64, validate=True)
    except ValueError:
        return None
    if b"PRIVATE KEY" not in cle:
        return None
    dossier = dossier or os.path.join(os.path.expanduser("~"), ".config", "empire-ia")
    chemin = os.path.join(dossier, CLE_RESULTATS)
    try:
        with open(chemin, "rb") as f:
            if f.read() == cle:
                return chemin
    except OSError:
        pass
    os.makedirs(dossier, exist_ok=True)
    provisoire = "%s.%d" % (chemin, os.getpid())
    fd = os.open(provisoire, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(cle)
    os.replace(provisoire, chemin)  # deux flux à la fois écrivent la même clé sans se gêner
    return chemin


def reglages_resultats(env, dossier_cle=None):
    """Réglages du stockage partagé des résultats, ou None (pas de clé donnée par Nomad : stockage local)."""
    cle = cle_resultats(env, dossier_cle)
    if cle is None:
        return None
    hote = env.get("EMPIRE_RESULTATS_HOTE") or RESULTATS_HOTE
    dossier = (env.get("EMPIRE_RESULTATS_DOSSIER") or RESULTATS_DOSSIER).rstrip("/")
    utilisateur = env.get("EMPIRE_RESULTATS_UTILISATEUR") or RESULTATS_UTILISATEUR
    port = int(env.get("EMPIRE_RESULTATS_PORT") or 22)
    return {"basepath": "sftp://%s%s" % (hote, dossier), "dossier": dossier,
            "settings": {"host": hote, "port": port, "username": utilisateur, "key_filename": cle,
                         "look_for_keys": False, "allow_agent": False, "timeout": 15}}


def nom_bloc(machine):
    """Nom du bloc RemoteFileSystem de cette machine (Prefect n'accepte qu'un bloc enregistré comme stockage de
    résultats ; le chemin de la clé dépend du compte et du système, donc un bloc par machine, réenregistré s'il change)."""
    slug = re.sub(r"[^a-z0-9-]+", "-", (machine or "machine").lower()).strip("-") or "machine"
    return "resultats-" + slug


def stockage_resultats(env=None):
    """Bloc officiel RemoteFileSystem de Prefect (sftp, fsspec + paramiko) si la tour répond ; None sinon."""
    r = reglages_resultats(os.environ if env is None else env)
    if r is None:
        print("RESULTATS locaux : aucune clé du stockage partagé (variable Nomad absente), reprise sur cette machine seulement")
        return None
    try:
        from prefect.filesystems import RemoteFileSystem
        bloc = RemoteFileSystem(basepath=r["basepath"], settings=r["settings"])
        bloc.filesystem.makedirs(r["dossier"], exist_ok=True)  # la tour répond et le dossier est là
        nom = nom_bloc(platform.node())
        try:
            existant = RemoteFileSystem.load(nom)
        except ValueError:  # bloc pas encore enregistré
            existant = None
        if existant is not None and existant.basepath == bloc.basepath and existant.settings == bloc.settings:
            bloc = existant
        else:
            bloc.save(nom, overwrite=True)
    except Exception as e:  # tour injoignable, paramiko absent : le scan tourne quand même, résultats locaux
        print("RESULTATS locaux : stockage partagé injoignable (%s : %s)" % (e.__class__.__name__, str(e)[:200]))
        return None
    print("RESULTATS partagés : %s (bloc remote-file-system/%s)" % (r["basepath"], nom))
    return bloc


def scanner_depot(depot):
    """Le long calcul : TruffleHog sur l'historique du dépôt. Rend les trouvailles (sans valeur de secret) et le bilan."""
    if hasattr(os, "nice"):
        os.nice(19)  # Linux : calcul de fond, jamais devant les services
    env = environnement(os.environ, os.environ.get("EMPIRE_GIT_DOSSIER"))
    debut = time.time()
    options = {}
    if os.name == "nt":  # Windows : calcul de fond, sous les applications d'Ocyan
        options["creationflags"] = subprocess.BELOW_NORMAL_PRIORITY_CLASS
    r = subprocess.run(commande(binaire_trufflehog(env), depot), capture_output=True, text=True, timeout=DELAI_S,
                       env=env, **options)
    if r.returncode != 0:
        raise RuntimeError("trufflehog rc=%d : %s" % (r.returncode, r.stderr.strip()[-400:]))
    trouves = lire_resultats(r.stdout)
    verifies = [t for t in trouves if t["verifie"]]
    bilan = {"machine": platform.node(), "coeurs": os.cpu_count(), "fils": concurrence(os.cpu_count()),
             "duree_s": round(time.time() - debut, 1), "verifies": len(verifies),
             "non_verifies": len(trouves) - len(verifies)}
    print("SECRETS %s" % json.dumps(bilan, ensure_ascii=False))
    return {"bilan": bilan, "verifies": verifies}


def juger_scan(resultat):
    """Échec visible (Prefect, exporteur officiel) si un secret est vérifié ; sinon le bilan."""
    verifies = resultat["verifies"]
    if verifies:
        raise RuntimeError("%d secret(s) vérifié(s) dans le dépôt public : %s" % (
            len(verifies), ", ".join("%s %s@%s" % (t["detecteur"], t["fichier"], t["commit"]) for t in verifies[:10])))
    return resultat["bilan"]


def chercher(depot=DEPOT):
    """Scan et jugement d'un seul tenant (hors Prefect)."""
    return juger_scan(scanner_depot(depot))


if flow is not None:
    @task(name=NOM_ETAPE_SCAN, cache_policy=INPUTS + TASK_SOURCE + RUN_ID,
          cache_expiration=timedelta(seconds=GARDE_SCAN_S), persist_result=True, result_serializer="json",
          retries=ESSAIS_SCAN, retry_delay_seconds=DELAIS_SCAN_S)
    def scanner(depot):
        return scanner_depot(depot)

    @task(name="juger", cache_policy=NO_CACHE, persist_result=False)
    def juger(resultat):
        return juger_scan(resultat)

    @flow(name=NOM_FLUX, log_prints=True, retries=ESSAIS_FLUX, retry_delay_seconds=DELAI_FLUX_S)
    def fuites_depot():
        stockage = stockage_resultats()
        etape = scanner.with_options(result_storage=stockage) if stockage is not None else scanner
        return juger(etape(DEPOT))
else:
    scanner = None
    juger = None
    fuites_depot = None


def variables_job(a):
    """Chemins propres à une machine ; avec --depot, aucun : le worker trouve trufflehog et git dans son PATH."""
    env = {"EMPIRE_TRUFFLEHOG": a.trufflehog, "EMPIRE_GIT_DOSSIER": a.git_dossier}
    return {"env": env} if not a.depot else {"env": {k: v for k, v in env.items() if v}}


def deployer(a):
    if flow is None:
        raise SystemExit("Prefect introuvable dans ce Python")
    from prefect.schedules import Interval
    if a.depot:
        # File portable (19/12) : code tiré du dépôt comme fuites-depot-nomad, aucun chemin du portable Windows.
        from prefect.runner.storage import GitRepository
        f = flow.from_source(source=GitRepository(url=DEPOT, branch=BRANCHE), entrypoint=ENTREE_DEPOT)
    else:
        dossier = os.path.abspath(os.path.expanduser(a.dossier))
        if not os.path.isfile(os.path.join(dossier, "fuites_depot.py")):
            raise SystemExit("fuites_depot.py absent de %s" % dossier)
        f = flow.from_source(source=dossier, entrypoint=ENTREE)
    ident = f.deploy(name="%s-%s" % (NOM_FLUX, a.file), work_pool_name=a.pool, work_queue_name=a.file,
                     schedule=Interval(INTERVALLE_S, anchor_date=ANCRE), job_variables=variables_job(a),
                     tags=ETIQUETTES, print_next_steps=False, ignore_warnings=True)
    print("SECRETS_DEPLOI %s/%s-%s id=%s pool=%s file=%s toutes les %d s" % (
        NOM_FLUX, NOM_FLUX, a.file, ident, a.pool, a.file, INTERVALLE_S))


def plan_nomad(a):
    """Ce que --deployer-nomad déploie : aucune machine, aucune variable propre à une machine."""
    return {"nom": NOM_NOMAD, "pool": a.pool, "file": FILE_NOMAD, "intervalle": INTERVALLE_NOMAD_S, "depot": DEPOT,
            "branche": BRANCHE, "entree": ENTREE_DEPOT, "concurrence": 1, "etiquettes": ETIQUETTES,
            "premiere_cle": "%s-premiere-%s" % (NOM_NOMAD, PREMIERE)}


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
                     concurrency_limit=p["concurrence"], tags=p["etiquettes"], print_next_steps=False,
                     ignore_warnings=True)
    # Première exécution tout de suite, une seule fois (même clé = même exécution), puis une fois par jour.
    run = run_deployment(name="%s/%s" % (NOM_FLUX, p["nom"]), timeout=0, idempotency_key=p["premiere_cle"])
    print("FUITES_NOMAD %s/%s id=%s pool=%s file=%s toutes les %d s ; premiere=%s etat=%s" % (
        NOM_FLUX, p["nom"], ident, p["pool"], p["file"], p["intervalle"], run.id, run.state_name))


def analyser(argv):
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--deployer", action="store_true")
    mode.add_argument("--deployer-nomad", dest="deployer_nomad", action="store_true")
    ap.add_argument("--pool", required=True)
    ap.add_argument("--file")
    ap.add_argument("--dossier")
    ap.add_argument("--trufflehog")
    ap.add_argument("--git-dossier", dest="git_dossier")
    ap.add_argument("--depot", action="store_true")
    a = ap.parse_args(argv)
    if a.deployer and not a.file:
        ap.error("--deployer demande --file")
    if a.deployer and not a.depot and not (a.dossier and a.trufflehog):
        ap.error("--deployer sans --depot demande --dossier et --trufflehog")
    return a


def tester():
    ko = []
    if lire_resultats('{"DetectorName": "X", "Verified": true, "Raw": "s"}') != [
            {"detecteur": "X", "verifie": True, "fichier": None, "commit": "", "ligne": None}]:
        ko.append("lecture")
    if commande("t")[1:3] != ["git", DEPOT]:
        ko.append("commande")
    if reglages_resultats({}, os.devnull) is not None:
        ko.append("stockage sans clé")
    if nom_bloc("DESKTOP-Ocyan_01") != "resultats-desktop-ocyan-01" or nom_bloc("") != "resultats-machine":
        ko.append("nom du bloc")
    try:
        juger_scan({"bilan": {}, "verifies": [{"detecteur": "X", "fichier": "f", "commit": "c"}]})
        ko.append("jugement")
    except RuntimeError:
        pass
    print("SECRETS_OK" if not ko else "SECRETS_KO " + " ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    arguments = analyser(sys.argv[1:])
    (deployer_nomad if arguments.deployer_nomad else deployer)(arguments)
