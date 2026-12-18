#!/usr/bin/env python3
"""Recherche de secrets dans l'historique du dépôt public empire-ia-gitops (eau, coordination 18/12 17:19Z).

Colle seulement : TruffleHog (trufflesecurity/trufflehog) fait la recherche et la vérification ; Prefect
(PrefectHQ/prefect) planifie toutes les heures sur la file « portable » du pool « eau », pour que ce calcul tourne sur le
portable et pas sur le VPS. Comble le TROU de porte-sentinelle (docs/PIECES_MAISON.md) pour le dépôt public. Le
résultat ne garde jamais la valeur d'un secret : détecteur, fichier, commit, ligne. Un secret vérifié fait échouer
l'exécution (visible dans Prefect et compté par l'exporteur officiel).

  fuites_depot.py --deployer --pool eau --file portable --dossier C:\\empire-ia\\prefect\\secrets \\
                   --trufflehog C:\\empire-ia\\outils\\trufflehog\\trufflehog.exe --git-dossier C:\\empire-ia\\outils\\mingit\\cmd
  fuites_depot.py --tester      essai sans serveur ; imprime SECRETS_OK
"""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time

DEPOT = "https://github.com/ocyanbrown-dot/empire-ia-gitops.git"
NOM_FLUX = "fuites-depot"
ENTREE = "fuites_depot.py:fuites_depot"
INTERVALLE_S = 3600
DELAI_S = 1200

try:
    from prefect import flow
except ImportError:  # --tester hors de l'environnement de Prefect
    flow = None


def commande(binaire, depot=DEPOT):
    return [binaire, "git", depot, "--json", "--no-update", "--results=verified,unknown"]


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


def chercher():
    if hasattr(os, "nice"):
        os.nice(19)  # Linux : calcul de fond, jamais devant les services
    env = environnement(os.environ, os.environ.get("EMPIRE_GIT_DOSSIER"))
    debut = time.time()
    r = subprocess.run(commande(binaire_trufflehog(env)), capture_output=True, text=True, timeout=DELAI_S, env=env)
    if r.returncode != 0:
        raise RuntimeError("trufflehog rc=%d : %s" % (r.returncode, r.stderr.strip()[-400:]))
    trouves = lire_resultats(r.stdout)
    verifies = [t for t in trouves if t["verifie"]]
    bilan = {"machine": platform.node(), "duree_s": round(time.time() - debut, 1), "verifies": len(verifies),
             "non_verifies": len(trouves) - len(verifies)}
    print("SECRETS %s" % json.dumps(bilan, ensure_ascii=False))
    if verifies:
        raise RuntimeError("%d secret(s) vérifié(s) dans le dépôt public : %s" % (
            len(verifies), ", ".join("%s %s@%s" % (t["detecteur"], t["fichier"], t["commit"]) for t in verifies[:10])))
    return bilan


if flow is not None:
    @flow(name=NOM_FLUX, log_prints=True, retries=0)
    def fuites_depot():
        return chercher()
else:
    fuites_depot = None


def variables_job(a):
    return {"env": {"EMPIRE_TRUFFLEHOG": a.trufflehog, "EMPIRE_GIT_DOSSIER": a.git_dossier}}


def deployer(a):
    if flow is None:
        raise SystemExit("Prefect introuvable dans ce Python")
    dossier = os.path.abspath(os.path.expanduser(a.dossier))
    if not os.path.isfile(os.path.join(dossier, "fuites_depot.py")):
        raise SystemExit("fuites_depot.py absent de %s" % dossier)
    f = flow.from_source(source=dossier, entrypoint=ENTREE)
    ident = f.deploy(name="%s-%s" % (NOM_FLUX, a.file), work_pool_name=a.pool, work_queue_name=a.file,
                     interval=INTERVALLE_S, job_variables=variables_job(a), print_next_steps=False, ignore_warnings=True)
    print("SECRETS_DEPLOI %s/%s-%s id=%s pool=%s file=%s toutes les %d s" % (
        NOM_FLUX, NOM_FLUX, a.file, ident, a.pool, a.file, INTERVALLE_S))


def analyser(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--deployer", action="store_true", required=True)
    ap.add_argument("--pool", required=True)
    ap.add_argument("--file", required=True)
    ap.add_argument("--dossier", required=True)
    ap.add_argument("--trufflehog", required=True)
    ap.add_argument("--git-dossier", dest="git_dossier")
    return ap.parse_args(argv)


def tester():
    ko = []
    if lire_resultats('{"DetectorName": "X", "Verified": true, "Raw": "s"}') != [
            {"detecteur": "X", "verifie": True, "fichier": None, "commit": "", "ligne": None}]:
        ko.append("lecture")
    if commande("t")[1:3] != ["git", DEPOT]:
        ko.append("commande")
    print("SECRETS_OK" if not ko else "SECRETS_KO " + " ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    deployer(analyser(sys.argv[1:]))
