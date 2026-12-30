#!/usr/bin/env python3
"""Sonde de travail (canari) du module 278 (Scrapling, D4Vinci/Scrapling) : pousse le battement Gatus modules_canari-scrapling.

Lancée toutes les 6 h (heure de Toronto) par le job Nomad raw_exec nomad/jobs/canari-scrapling.nomad.hcl, sur la tour,
avec le Python du venv officiel scrapling (roles/outils_utilisateur, {{ scrapling_venv }}). Elle prouve le VRAI métier du
module : une adresse donne une page rendue en Markdown NON VIDE portant le titre attendu. Elle récupère la page canari
(example.com, RFC 2606, statique et stable) via Scrapling Fetcher (curl_cffi, HTTP pur, aucun navigateur ; mode anti-robot
ÉTEINT, Ocyan 16/12 01:25), en tire le <title> et le Markdown, puis pousse à Gatus (tunnel gatus-vers-tour,
127.0.0.1:18090) success=true seulement si le titre contient le titre attendu ET le Markdown est non vide ; sinon
success=false avec la raison. Gatus (VPS) lit ce battement, Prometheus le scrape -> SLO scrapling-travail (slo/scrapling.yaml).
26 h sans battement = rouge (dead-man, fenêtre de la fiche).

La logique de VÉRIFICATION (rendu_ok) n'utilise que la bibliothèque standard : testable hors ligne, sans Scrapling. Le
fetch + le rendu Markdown (Scrapling + markdownify) sont importés paresseusement dans main(), donc l'import du module ne
dépend d'aucun paquet tiers (le test red/green tourne sans Scrapling installé).
"""
import os
import re
import sys
import urllib.request

MIN_MARKDOWN = 20  # « non vide » : au moins quelques caractères utiles après nettoyage


def rendu_ok(titre, markdown, titre_attendu, min_markdown=MIN_MARKDOWN):
    """(ok, raison) : vrai si le titre contient titre_attendu (insensible à la casse) ET le Markdown est non vide.

    Prouve que Scrapling a rendu la BONNE page (bon titre) en Markdown réel, pas une page vide ou une erreur."""
    titre = (titre or "").strip()
    md = (markdown or "").strip()
    attendu = (titre_attendu or "").strip()
    if not titre:
        return False, "titre absent"
    if attendu and attendu.lower() not in titre.lower():
        return False, "titre inattendu (%r)" % titre[:40]
    if len(md) < min_markdown:
        return False, "markdown vide ou trop court (%d < %d)" % (len(md), min_markdown)
    return True, "titre=%r, markdown %d caracteres" % (titre[:40], len(md))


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


def recupere(url, titre_attendu):
    """(ok, raison) : récupère l'URL avec Scrapling (HTTP pur, sans navigateur) et vérifie le rendu Markdown.

    Scrapling et markdownify sont importés ici (paresseux) : l'échec d'import compte comme sonde rouge, avec la raison."""
    from scrapling.fetchers import Fetcher  # curl_cffi, aucun navigateur (ne jamais lancer `scrapling install`)
    import markdownify  # noqa: F401  # requis par page.markdown() ; import explicite pour échouer clairement s'il manque

    page = Fetcher.get(url, timeout=25)
    statut = getattr(page, "status", None)
    if statut != 200:
        return False, "http-%s" % statut
    titre = page.css("title::text").get() or ""
    markdown = page.markdown(main_content_only=True) or ""
    return rendu_ok(titre, markdown, titre_attendu)


def main():
    url = os.environ.get("SCRAPLING_URL", "https://example.com")
    titre_attendu = os.environ.get("TITRE_ATTENDU", "Example Domain")
    gatus = os.environ.get("GATUS_URL", "http://127.0.0.1:18090")
    cle = os.environ.get("GATUS_CLE", "modules_canari-scrapling")
    token = os.environ.get("GATUS_TOKEN", "")
    try:
        ok, raison = recupere(url, titre_attendu)
    except Exception as e:  # noqa: BLE001 - toute panne (import, réseau, parsing) = sonde rouge, avec la raison
        ok, raison = False, "%s-%s" % (type(e).__name__, str(e)[:60])
    print("SCRAPLING_CANARI %s : %s (%s)" % ("OK" if ok else "ECHEC", raison, url))
    if not token:
        print("GATUS_TOKEN absent : battement non poussé", file=sys.stderr)
        return 0
    try:
        code = pousse(gatus, cle, token, ok, "" if ok else raison)
        print("battement poussé (%s), code HTTP %s" % ("vert" if ok else "rouge", code))
    except Exception as e:  # noqa: BLE001
        print("battement non envoyé : %s" % e, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
