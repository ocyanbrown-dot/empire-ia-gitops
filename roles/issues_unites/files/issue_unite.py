#!/usr/bin/env python3
"""Issue d'une unité systemd --user : distingue « rien à faire », « quota Ghost épuisé » et « module retiré ou hors
focus » d'une vraie panne (FOCUS points 4 et 5, ADR 0015). Géré par empire-ia-gitops (rôle issues_unites).

Usage : issue_unite.py <unité> -- <commande d'origine…>

La commande d'origine tourne telle quelle ; sa sortie passe intacte dans le journal. Après coup, et seulement selon la
règle déclarée pour l'unité dans config/issues_unites.json (écrit par Ansible) :
  - rien_a_lancer : code de « rien à lancer » sans aucun lancement en échec pendant ce passage -> 0 ;
  - quota_glm : seules des lignes qui dépendent de GLM échouent ET etat/ghost_quota.json, frais, dit « épuisé »
    -> code_quota (déclaré succès de l'unité par SuccessExitStatus) ;
  - lots : chaque ECHEC vise un module déclaré retiré (avec son remplaçant, dont la sonde Gatus doit être verte) ou
    hors focus (chaîne Reel obsolète, FOCUS 17/12 16:21) -> 0.
Tout autre cas garde le code d'origine : une vraie panne reste un échec. Échec fermé : fichier illisible, Gatus
injoignable, ECHEC non reconnu = code d'origine. L'issue est écrite dans etat/issues_unites.json : jamais un statut
de module (charte, règle 0), seulement pourquoi l'unité a fini ainsi.
"""
import fcntl
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

CONFIG = os.environ.get("ISSUES_UNITES_CONFIG") or os.path.expanduser("~/empire-ia/config/issues_unites.json")
ECHEC = re.compile(r"ECHEC\s+(?:ligne\s+)?(\S+)(.*?)(?:\brc=(\d+)|$)")


def lire_json(chemin, defaut=None):
    try:
        with open(chemin, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defaut


def echecs(lignes):
    """[(id, texte de la ligne ECHEC avant « rc= »)] dans l'ordre, sans doublon."""
    vus, out = set(), []
    for l in lignes:
        m = ECHEC.search(l)
        if m and m.group(1) not in vus:
            vus.add(m.group(1))
            out.append((m.group(1), (m.group(1) + m.group(2)).strip()))
    return out


def gatus_vert(url, nom):
    """True / False selon le dernier résultat de la sonde ; None si Gatus est injoignable ou la sonde absente."""
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/api/v1/endpoints/statuses", timeout=10) as r:
            for e in json.load(r):
                if e.get("name") == nom or e.get("key", "").endswith("_" + nom):
                    res = e.get("results") or []
                    return bool(res and res[-1].get("success"))
    except Exception:  # Gatus injoignable : rien n'est prouvé
        return None
    return None


def regle_rien_a_lancer(r, rc, debut, _sortie):
    if rc != int(r.get("code_rien", 3)):
        return None
    journal = r["journal"]
    if not os.path.exists(journal):
        return "rien à lancer (aucun lancement tenté pendant ce passage)"
    try:
        with open(journal, encoding="utf-8") as f:
            for l in f:
                try:
                    e = json.loads(l)
                except ValueError:
                    continue
                if e.get("echec") and float(e.get("t", 0)) >= int(debut):
                    return None  # un lancement a vraiment échoué : c'est une panne
    except OSError:
        return None
    return "rien à lancer : file vide et chaque candidat déjà fait ou absent (aucun lancement en échec)"


def regle_quota_glm(r, rc, debut, sortie):
    if rc == 0:
        return None
    ids = {i for i, _ in echecs(sortie)}
    flux = r.get("flux_json")
    if flux and os.path.exists(flux) and os.path.getmtime(flux) >= debut:
        ids |= {str(k[0]) for k in (lire_json(flux, {}) or {}).get("ko", []) if k}
    glm = {str(x) for x in r["lignes_glm"]}
    if not ids or not ids <= glm:
        return None
    q, chemin = lire_json(r["ghost_quota"]), r["ghost_quota"]
    if not q or not q.get("epuise") or time.time() - os.path.getmtime(chemin) > float(r.get("quota_age_max_s", 900)):
        return None  # quota non épuisé (ou lecture périmée) : la ligne GLM est en panne, pas en attente
    return "%s : ligne(s) %s en attente du quota, pas en panne" % (q.get("message") or "quota Ghost épuisé",
                                                                    ", ".join(sorted(ids)))


def regle_lots(r, rc, _debut, sortie, gatus=gatus_vert):
    if rc == 0:
        return None
    ko = echecs(sortie)
    if not ko:
        return None
    raisons = []
    for i, texte in ko:
        decl = next((d for d in r["declares"] if d["cle"] in texte), None)
        if decl is None:
            return None  # ECHEC d'un module en service attendu : vraie panne
        if decl["statut"] == "retire":
            sondes = decl["sonde_remplacant"]
            sondes = [sondes] if isinstance(sondes, str) else list(sondes)
            for n in sondes:
                vert = gatus(r["gatus_url"], n)
                if not vert:
                    print("TROU %s : remplaçant %s, sonde %s %s" % (i, decl["remplacant"], n,
                          "rouge" if vert is False else "illisible"))
                    return None  # jamais retiré sans suite (FOCUS point 5)
            raisons.append("%s retiré (%s), remplacé par %s (sondes %s vertes)" % (i, decl["decision"], decl["remplacant"],
                                                                                  ", ".join(sondes)))
        else:
            raisons.append("%s hors focus (%s)" % (i, decl["decision"]))
    return " ; ".join(raisons)


REGLES = {"rien_a_lancer": regle_rien_a_lancer, "quota_glm": regle_quota_glm, "lots": regle_lots}


def noter(etat, unite, d):
    os.makedirs(os.path.dirname(etat), exist_ok=True)
    with open(etat + ".verrou", "w") as v:
        fcntl.flock(v, fcntl.LOCK_EX)
        tout = lire_json(etat, {}) or {}
        tout[unite] = d
        t = etat + ".tmp"
        with open(t, "w", encoding="utf-8") as f:
            json.dump(tout, f, ensure_ascii=False, indent=1)
        os.replace(t, etat)


def main(argv):
    if len(argv) < 3 or argv[1] != "--":
        print(__doc__)
        return 64
    unite, cmd = argv[0], argv[2:]
    conf = lire_json(CONFIG, {}) or {}
    r = (conf.get("unites") or {}).get(unite)
    debut = time.time()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    sortie = []
    for l in p.stdout:
        sys.stdout.write(l)
        sys.stdout.flush()
        sortie.append(l.rstrip("\n"))
    rc = p.wait()
    issue, code, raison = ("succes", 0, "") if rc == 0 else ("echec", rc, "")
    if r and rc != 0:
        if r["regle"] == "lots":
            r = {**r, "gatus_url": conf.get("gatus_url", "http://127.0.0.1:8090")}
        try:
            raison = REGLES[r["regle"]](r, rc, debut, sortie)
        except Exception as e:  # règle cassée : on garde le vrai code
            print("ISSUE illisible (%s) : code d'origine gardé" % e.__class__.__name__)
            raison = None
        if raison:
            issue, code = r["regle"], int(r.get("code_issue", 0))
            print("ISSUE %s (code d'origine %d, rendu %d) : %s" % (r["regle"], rc, code, raison))
    try:
        noter(conf.get("etat") or os.path.expanduser("~/empire-ia/etat/issues_unites.json"), unite,
              {"heure": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "code_origine": rc, "code_rendu": code, "issue": issue,
               "raison": raison or "", "echecs": [i for i, _ in echecs(sortie)]})
    except OSError as e:
        print("issues_unites.json non écrit (%s)" % e.__class__.__name__)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
