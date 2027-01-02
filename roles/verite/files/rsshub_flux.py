#!/usr/bin/env python3
"""Sonde de travail du module 337 (RSSHub, DIYgod/RSSHub) : pousse le battement Gatus modules_rsshub-flux.

Lancée toutes les 30 min par le job Nomad cadencé nomad/jobs/rsshub-flux.nomad.hcl (épinglé tour pour le tunnel Gatus
seulement). Elle lit une route de RSSHub PAR LE MAILLAGE — l'adresse vient de RSSHUB_URL, posée par le job à partir du
service Nomad « rsshub » (nomadService) : la sonde suit RSSHub où qu'il soit placé, plus aucune adresse 127.0.0.1 en dur.
Elle prouve que RSSHub sert un flux DATÉ et FRAIS, et pousse à Gatus (par le tunnel gatus-vers-tour, 127.0.0.1:18090)
success=true seulement si au moins un élément est daté de moins de FENETRE_H heures ; sinon success=false avec la raison.
Gatus (VPS) lit ce battement, Prometheus le scrape -> SLO rsshub-travail (slo/rsshub.yaml). 75 min sans battement = rouge.

Route /github/trending écartée (recon 30/12, docs.rsshub.app + lib/routes/github/trending.tsx) : elle EXIGE
GITHUB_ACCESS_TOKEN (ConfigNotFoundError sinon) et n'émet AUCUN <pubDate> par élément (seul le <lastBuildDate> du canal
vaut l'heure de génération) -> « moins de 24 h » n'y est pas mesurable. La route /hackernews est anonyme
(requireConfig:false) et date chaque élément (parseDate sur l'heure de soumission) : vraie fraîcheur, sans jeton.

Bibliothèque standard seulement (image officielle python:3.12-slim), aucun paquet tiers.
"""
import email.utils
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone


def _dates_items(xml_bytes):
    """Dates (datetime aware) des <pubDate> de chaque <item> du flux RSS ; élément sans date lisible ignoré."""
    dates = []
    racine = ET.fromstring(xml_bytes)
    for item in racine.iter("item"):
        p = item.find("pubDate")
        texte = (p.text or "").strip() if p is not None else ""
        if not texte:
            continue
        try:
            d = email.utils.parsedate_to_datetime(texte)
        except (TypeError, ValueError):
            continue
        if d is None:
            continue
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        dates.append(d)
    return dates


def frais_dans_la_fenetre(xml_bytes, maintenant=None, fenetre_h=24):
    """(frais, raison) : vrai si >=1 élément est daté de moins de fenetre_h heures.

    Une date future (horloge décalée) compte comme fraîche. Flux illisible ou sans élément daté : faux."""
    if maintenant is None:
        maintenant = datetime.now(timezone.utc)
    try:
        dates = _dates_items(xml_bytes)
    except ET.ParseError as e:
        return False, "xml-illisible-%s" % type(e).__name__
    if not dates:
        return False, "aucun element date"
    recent = max(dates)
    age_h = (maintenant - recent).total_seconds() / 3600.0
    if age_h < fenetre_h:
        return True, "%d elements, plus recent il y a %.1f h" % (len(dates), max(age_h, 0.0))
    return False, "plus recent des %d elements date de %.1f h (>= %d h)" % (len(dates), age_h, fenetre_h)


def _nettoie(texte):
    """Raison réduite à des caractères sûrs pour le paramètre error de l'URL Gatus."""
    return re.sub(r"[^A-Za-z0-9.]+", "-", texte).strip("-")[:48] or "stale"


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


def main():
    # RSSHUB_URL est posée par le job (service « rsshub » du maillage, nomadService). Le défaut 127.0.0.1 n'est qu'un
    # dernier recours pour un essai manuel sur la machine de RSSHub ; en service, l'adresse vient toujours de l'env.
    base = os.environ.get("RSSHUB_URL", "http://127.0.0.1:1200").rstrip("/")
    route = os.environ.get("RSSHUB_ROUTE", "/hackernews")
    gatus = os.environ.get("GATUS_URL", "http://127.0.0.1:18090")
    cle = os.environ.get("GATUS_CLE", "modules_rsshub-flux")
    token = os.environ.get("GATUS_TOKEN", "")
    fenetre = int(os.environ.get("FENETRE_H", "24"))
    try:
        with urllib.request.urlopen(base + route, timeout=25) as r:
            corps = r.read()
        frais, raison = frais_dans_la_fenetre(corps, fenetre_h=fenetre)
    except Exception as e:  # noqa: BLE001 - toute panne du flux = sonde rouge, avec la raison
        frais, raison = False, "%s-%s" % (type(e).__name__, str(e)[:60])
    print("RSSHUB_FLUX %s : %s (%s%s)" % ("OK" if frais else "ECHEC", raison, base, route))
    if not token:
        print("GATUS_TOKEN absent : battement non poussé", file=sys.stderr)
        return 0
    try:
        code = pousse(gatus, cle, token, frais, "" if frais else raison)
        print("battement poussé (%s), code HTTP %s" % ("vert" if frais else "rouge", code))
    except Exception as e:  # noqa: BLE001
        print("battement non envoyé : %s" % e, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
