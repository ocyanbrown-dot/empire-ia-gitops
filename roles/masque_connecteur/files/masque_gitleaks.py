#!/usr/bin/env python3
"""Masque du connecteur « Cloudfare MPC » (mcp-duet) : quels chemins de ~/.hermes, ~/empire-ia et ~/duet cacher.

Remplace la pièce maison generer_masque.py (grep -a de tout le contenu, toutes les 30 min, 180 s de CPU du VPS :
cause des pointes à :02 et :32 du 18/12). La recherche par contenu est faite par gitleaks (gitleaks/gitleaks, règles
par défaut + le motif de l'ancien masque, gitleaks_masque.toml). Ce script n'est que de la colle :
  - les noms de fichiers et dossiers de secrets (.env, *.pem, .ssh...) : liste de noms, sans lire le contenu ;
  - gitleaks ne relit que les fichiers dont le ctime a bougé depuis le début du passage précédent (écriture,
    déplacement, droits) ; un passage complet par jour ; les trouvailles des fichiers non relus sont gardées ;
  - une erreur de gitleaks ne rétrécit jamais le masque : rien n'est écrit, sortie 1, tout est relu au passage suivant.
Sortie : 0 masque inchangé, 10 changé (avec --appliquer : redémarre mcp-duet), 1 échec. Aucune valeur de secret n'est
lue ni écrite par ce script (gitleaks --redact, seul le champ File du rapport est gardé)."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time

H = os.path.expanduser("~")
RACINES = [f"{H}/.hermes", f"{H}/empire-ia", f"{H}/duet"]
ICI = os.path.dirname(os.path.abspath(__file__))
UN_JOUR = 86400
# Élagués comme l'ancien masque (par nom de dossier ou chemin), plus le dossier de ce module.
ELAGUE_NOMS = {"node_modules", "_venvs", ".git", "pw-browsers", "hermes-agent", "site-packages", "__pycache__"}
ELAGUE_PREFIXES = ("venv-", ".venv")
ELAGUE_CHEMINS = {f"{H}/empire-ia/ingestion", f"{H}/.hermes/tools", f"{H}/.hermes/installs",
                  f"{H}/empire-ia/vole/mcp-duet", f"{H}/empire-ia/masque_connecteur"}
NOM = re.compile(r"(^\.env(\..*)?$)|(\.env$)|(\.env\.)|(^auth\.json$)|(\.(pem|key|p12|pfx|enc|gpg|asc)$)|(^claude\.env$)"
                 r"|(^credentials)|(^google_(client_secret|token)\.json$)|(^\.bridge-token)|(^tctoken-)"
                 r"|(^id_(rsa|ed25519|ecdsa|dsa))|(cles_autorisees)|(^dns_txt_token)|(^\.netrc$)|(^\.pgpass$)"
                 r"|(^secrets?\.(json|ya?ml|txt|env)$)|(^\.npmrc$)|(^\.pypirc$)")
DOSSIERS_NOM = {".ssh", ".gnupg", ".aws", ".kube", "secrets", ".secrets"}
DOSSIERS_FIXES = [f"{H}/.hermes/whatsapp/session", f"{H}/.ssh", f"{H}/.gnupg", f"{H}/.hermes/laya.key"]
TAILLE_MAX = 50 * 1024 * 1024


def elague(chemin, nom):
    return nom in ELAGUE_NOMS or nom.startswith(ELAGUE_PREFIXES) or chemin in ELAGUE_CHEMINS


def parcourir(depuis):
    """Un seul parcours : chemins masqués par leur nom, et fichiers à relire (ctime >= depuis, ou tous si None)."""
    par_nom = set(p for p in DOSSIERS_FIXES if os.path.lexists(p))
    a_lire, presents, ecartes = [], set(), set()
    for r in RACINES:
        for d, sous, fs in os.walk(r, followlinks=False):
            garde = []
            for s in sous:
                p = os.path.join(d, s)
                if s in DOSSIERS_NOM:
                    par_nom.add(p)
                    ecartes.add(p)
                elif elague(p, s):
                    ecartes.add(p)
                else:
                    garde.append(s)
            sous[:] = garde
            for f in fs:
                p = os.path.join(d, f)
                if NOM.search(f):
                    par_nom.add(p)
                try:
                    st = os.lstat(p)
                except OSError:
                    continue
                if not os.path.isfile(p) or os.path.islink(p) or st.st_size >= TAILLE_MAX:
                    ecartes.add(p)
                    continue
                presents.add(p)
                if depuis is None or st.st_ctime >= depuis:
                    a_lire.append(p)
    return par_nom, a_lire, presents, ecartes


def cibles_completes(ecartes):
    """Passage complet : gitleaks lit un dossier entier quand rien d'écarté n'est dessous, sinon on descend
    (fichiers un par un à ce niveau). Peu d'appels, et jamais un dossier élagué (node_modules, venvs) n'est lu."""
    sous = set()
    for e in ecartes:
        q = e
        while "/" in q:
            q = q.rsplit("/", 1)[0]
            if q in sous:
                break
            sous.add(q)
    cibles = []

    def couvrir(d):
        if d not in sous:
            cibles.append(d)
            return
        try:
            noms = sorted(os.listdir(d))
        except OSError:
            return
        for n in noms:
            p = os.path.join(d, n)
            if p in ecartes or os.path.islink(p):
                continue
            if os.path.isdir(p):
                couvrir(p)
            elif os.path.isfile(p):
                cibles.append(p)

    for r in RACINES:
        if os.path.isdir(r):
            couvrir(r)
    return cibles


def gitleaks(exe, conf, cible):
    """Fichiers où gitleaks trouve un secret dans cible (fichier ou dossier). Lève RuntimeError sur toute erreur."""
    with tempfile.TemporaryDirectory(prefix="masque-") as t:
        rapport = os.path.join(t, "r.json")
        argv = [exe, "dir", cible, "--no-banner", "--redact", "--exit-code", "0", "--log-level", "error",
                "--max-target-megabytes", "50", "--report-format", "json", "--report-path", rapport]
        if conf:
            argv += ["--config", conf]
        r = subprocess.run(argv, capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(rapport):
            raise RuntimeError("gitleaks code %s : %s" % (r.returncode, (r.stderr or "")[-300:]))
        return {x["File"] for x in json.load(open(rapport)) if x.get("File")}


def ecrire_rapport(chemin, lignes):
    """Rapport lisible par le connecteur (etat/masque_gitleaks.txt), remplacé d'un coup."""
    if not chemin:
        return
    with open(chemin + ".tmp", "w") as fh:
        fh.write("\n".join(lignes) + "\n")
    os.replace(chemin + ".tmp", chemin)


def ecrire_json(chemin, donnees):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin + ".tmp", "w") as fh:
        json.dump(donnees, fh, indent=1)
    os.replace(chemin + ".tmp", chemin)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gitleaks", default=f"{H}/.local/bin/gitleaks")
    ap.add_argument("--config", default=os.path.join(ICI, "gitleaks_masque.toml"))
    ap.add_argument("--sortie", default=f"{H}/empire-ia/masque_connecteur/masque.json")
    ap.add_argument("--comparer", help="masque.json de l'ancien masque : chemins qu'il cache et que celui-ci ne cache pas")
    ap.add_argument("--rapport", help="fichier texte lisible du passage (etat/masque_gitleaks.txt)")
    ap.add_argument("--appliquer", action="store_true", help="si le masque change, redémarre mcp-duet.service")
    a = ap.parse_args()
    conf = a.config if os.path.exists(a.config) else None
    f_etat = os.path.join(os.path.dirname(a.sortie), "etat.json")
    try:
        etat = json.load(open(f_etat))
    except (OSError, ValueError):
        etat = {}
    debut = time.time()
    complet = "debut" not in etat or debut - etat.get("complet", 0) >= UN_JOUR
    mode = "complet" if complet else "modifies"
    # Écrit avant le travail : un passage tué en route (délai de systemd) laisse « en cours » visible.
    ecrire_rapport(a.rapport, [f"{time.strftime('%d/%m %H:%M:%S')} MASQUE gitleaks : passage {mode} en cours"])
    par_nom, a_lire, presents, ecartes = parcourir(None if complet else etat["debut"])
    trouves = set()
    try:
        for c in (cibles_completes(ecartes) if complet else a_lire):
            trouves |= gitleaks(a.gitleaks, conf, c) & presents
    except RuntimeError as e:
        print("MASQUE : ÉCHEC, rien écrit, tout sera relu au prochain passage :", e)
        ecrire_rapport(a.rapport, [f"{time.strftime('%d/%m %H:%M:%S')} MASQUE gitleaks : ÉCHEC du passage {mode} "
                                   f"après {round(time.time() - debut, 1)} s, masque inchangé : {str(e)[:200]}"])
        return 1
    relus = set(presents) if complet else set(a_lire)
    contenu = {p for p in etat.get("contenu", []) if p in presents and p not in relus} | trouves
    masque = par_nom | contenu
    fin = sorted(p for p in masque if not any(p != q and p.startswith(q + "/") for q in masque))
    sceau = hashlib.sha256("\n".join(fin).encode()).hexdigest()
    try:
        ancien = json.load(open(a.sortie)).get("sceau")
    except (OSError, ValueError):
        ancien = None
    ecrire_json(a.sortie, {"genere": time.strftime("%Y-%m-%dT%H:%M:%S"), "outil": "gitleaks",
                           "mode": "complet" if complet else "modifies", "lus": len(a_lire), "nb": len(fin),
                           "dont_par_contenu": len(contenu), "duree_s": round(time.time() - debut, 1),
                           "sceau": sceau, "chemins": fin})
    ecrire_json(f_etat, {"debut": debut, "complet": debut if complet else etat["complet"], "contenu": sorted(contenu)})
    if a.rapport:
        lignes = [f"{time.strftime('%d/%m %H:%M:%S')} MASQUE gitleaks : mode {mode}, "
                  f"{len(a_lire)} fichiers lus, {round(time.time() - debut, 1)} s, {len(fin)} chemins cachés"]
        if a.comparer:
            try:
                vieux = json.load(open(a.comparer))
                manque = sorted(set(vieux.get("chemins", [])) - set(fin))
                manque = [m for m in manque if not any(m.startswith(q + "/") for q in fin)]
                lignes.append(f"ancien masque ({vieux.get('genere')}) : {vieux.get('nb')} chemins ; "
                              f"cachés par l'ancien et pas par gitleaks : {len(manque)}")
                lignes += ["  " + m for m in manque[:200]]
            except (OSError, ValueError) as e:
                lignes.append(f"ancien masque illisible : {e}")
        ecrire_rapport(a.rapport, lignes)
    if ancien == sceau:
        print(f"MASQUE inchangé : {len(fin)} chemins, {len(a_lire)} fichiers lus par gitleaks")
        return 0
    print(f"MASQUE changé : {len(fin)} chemins, {len(a_lire)} fichiers lus par gitleaks -> {a.sortie}")
    if a.appliquer and subprocess.run(["systemctl", "--user", "try-restart", "mcp-duet.service"]).returncode:
        print("ÉCHEC du redémarrage de mcp-duet")
        return 1
    return 10


if __name__ == "__main__":
    sys.exit(main())
