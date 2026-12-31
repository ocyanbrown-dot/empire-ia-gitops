#!/usr/bin/env python3
"""Sonde de travail du module 338 (changedetection.io) : pousse le battement Gatus modules_changedetection-releve.

Lancée toutes les 6 h par le job Nomad cadencé nomad/jobs/changedetection-releve.nomad.hcl (tour, réseau host). Elle
pilote l'API v1 de changedetection.io sur la tour (127.0.0.1:5338, header x-api-key, jeton AUTO-GÉNÉRÉ lu dans le
datastore monté /datastore/changedetection.json), s'assure que les 4 pages de nouveautés sans flux sont bien suivies,
force leur relecture, puis pousse à Gatus (tunnel gatus-vers-tour, 127.0.0.1:18090) success=true SEULEMENT si les 4
ont été relues depuis moins de FENETRE (7 h) et SANS erreur ; sinon success=false avec la raison. Gatus (VPS) lit ce
battement, Prometheus le scrape -> SLO changedetection-travail (slo/changedetection.yaml). 7 h sans battement = rouge.

La DÉTECTION de changement elle-même est faite par changedetection.io (outil officiel) : ce script ne fait que de la
configuration (créer les watches si absents), déclencher une relecture et JUGER le relevé pour le battement — une sonde
de preuve, pas de la logique métier maison.

Pages suivies (recon 31/12 : les 4 renvoient 200 depuis la tour ; z.ai/blog renvoyait 404 -> org Hugging Face zai-org,
où Z.ai publie GLM) : OpenAI et Anthropic ont une vraie page « news » ; Z.ai et NousResearch n'en ont pas de propre, on
suit leur page d'organisation Hugging Face (nouvelles sorties de modèles, rendu serveur stable).

Bibliothèque standard seulement (image officielle python:3.12-slim), aucun paquet tiers.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

CIBLES = [
    "https://openai.com/news/",
    "https://www.anthropic.com/news",
    "https://huggingface.co/zai-org",
    "https://huggingface.co/NousResearch",
]


def verdict(etats, cibles, maintenant, fenetre_s):
    """(ok, raison). ok seulement si CHAQUE cible a un last_checked de moins de fenetre_s ET aucune erreur.

    etats : {url: {"last_checked": int (secondes Unix, 0 si jamais), "last_error": False|None|str}}.
    last_error : False ou None = pas d'erreur ; une chaîne = erreur de relecture. Une cible absente du relevé = échec
    (jamais vert par défaut). C'est ce qui empêche une page jamais relue ou en erreur de passer pour surveillée."""
    manquants = [u for u in cibles if u not in etats]
    if manquants:
        return False, "watch absent: " + " ".join(manquants)
    vieux, errones = [], []
    for u in cibles:
        e = etats[u]
        lc = e.get("last_checked") or 0
        le = e.get("last_error")
        if le not in (False, None, "", "false", "False"):
            errones.append(u)
        elif not lc or (maintenant - lc) > fenetre_s:
            vieux.append(u)
    if errones:
        return False, "erreur de relecture: " + " ".join(errones)
    if vieux:
        return False, "relecture trop ancienne: " + " ".join(vieux)
    return True, "%d/%d pages relues sans erreur dans la fenetre" % (len(cibles), len(cibles))


def _nettoie(texte):
    """Raison réduite à des caractères sûrs pour le paramètre error de l'URL Gatus."""
    return re.sub(r"[^A-Za-z0-9.]+", "-", texte).strip("-")[:48] or "echec"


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


def lire_jeton(datastore, timeout=90):
    """Jeton d'API auto-généré par changedetection.io dans settings.application.api_access_token."""
    fin = time.time() + timeout
    while time.time() < fin:
        try:
            d = json.load(open(datastore, encoding="utf-8"))
            t = d.get("settings", {}).get("application", {}).get("api_access_token")
            if t:
                return t
        except Exception:  # noqa: BLE001 - datastore pas encore écrit au 1er démarrage
            pass
        time.sleep(2)
    return None


def api(base, token, methode, chemin, corps=None, timeout=30):
    """Appel API v1 (header x-api-key). Renvoie (code_http, objet_json_ou_texte)."""
    url = base.rstrip("/") + chemin
    data = json.dumps(corps).encode() if corps is not None else None
    req = urllib.request.Request(url, data=data, method=methode)
    req.add_header("x-api-key", token)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            brut = r.read().decode("utf-8", "replace").strip()
            try:
                return r.status, (json.loads(brut) if brut else None)
            except ValueError:
                return r.status, brut
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]
    except Exception as e:  # noqa: BLE001 - toute panne API = sonde rouge, avec la raison
        return 0, "ERR:%s" % type(e).__name__


def main():
    datastore = os.environ.get("CD_DATASTORE", "/datastore/changedetection.json")
    base = os.environ.get("CD_BASE", "http://127.0.0.1:5338")
    gatus = os.environ.get("GATUS_URL", "http://127.0.0.1:18090")
    cle = os.environ.get("GATUS_CLE", "modules_changedetection-releve")
    token_gatus = os.environ.get("GATUS_TOKEN", "")
    fenetre_s = int(os.environ.get("CD_FENETRE_S", "25200"))
    poll_s = int(os.environ.get("CD_POLL_S", "240"))
    debut = int(time.time())

    def fin(ok, raison):
        print("CHANGEDETECTION_RELEVE %s : %s" % ("OK" if ok else "ECHEC", raison))
        if not token_gatus:
            print("GATUS_TOKEN absent : battement non poussé", file=sys.stderr)
            return 0
        try:
            code = pousse(gatus, cle, token_gatus, ok, "" if ok else raison)
            print("battement poussé (%s), code HTTP %s" % ("vert" if ok else "rouge", code))
        except Exception as e:  # noqa: BLE001
            print("battement non envoyé : %s" % e, file=sys.stderr)
        return 0

    jeton = lire_jeton(datastore)
    if not jeton:
        return fin(False, "jeton-api-introuvable")

    st, lst = api(base, jeton, "GET", "/api/v1/watch")
    if st != 200 or not isinstance(lst, dict):
        return fin(False, "liste-api-%s" % st)
    url_uuid = {w["url"]: u for u, w in lst.items() if isinstance(w, dict) and w.get("url")}

    # Créer les watches manquants (idempotent : le datastore persiste, donc une seule fois en pratique).
    for u in CIBLES:
        if u not in url_uuid:
            st, rep = api(base, jeton, "POST", "/api/v1/watch", {"url": u})
            if isinstance(rep, dict) and rep.get("uuid"):
                url_uuid[u] = rep["uuid"]

    # Forcer la relecture des 4 (cadence 6 h déterministe, indépendante du planificateur interne).
    for u in CIBLES:
        if u in url_uuid:
            api(base, jeton, "GET", "/api/v1/watch/%s?recheck=1" % url_uuid[u])

    # Attendre que les 4 relectures forcées aboutissent (last_checked postérieur au début), sinon délai.
    etats = {}
    fin_poll = time.time() + poll_s
    while True:
        etats = {}
        tous = True
        for u in CIBLES:
            uuid = url_uuid.get(u)
            if not uuid:
                tous = False
                continue
            st, w = api(base, jeton, "GET", "/api/v1/watch/%s" % uuid)
            if st == 200 and isinstance(w, dict):
                etats[u] = {"last_checked": w.get("last_checked") or 0, "last_error": w.get("last_error")}
                if (etats[u]["last_checked"] or 0) < debut:
                    tous = False
            else:
                tous = False
        if tous or time.time() >= fin_poll:
            break
        time.sleep(5)

    ok, raison = verdict(etats, CIBLES, int(time.time()), fenetre_s)
    return fin(ok, raison)


if __name__ == "__main__":
    sys.exit(main())
