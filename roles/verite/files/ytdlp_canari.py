#!/usr/bin/env python3
"""Sonde de travail (canari) du module 395 (yt-dlp, yt-dlp/yt-dlp) : pousse le battement Gatus modules_canari-yt-dlp.

Lancée toutes les 6 h (heure de Toronto) par le job Nomad raw_exec nomad/jobs/canari-yt-dlp.nomad.hcl, sur la tour. Elle
prouve le VRAI métier du module : yt-dlp résout une vidéo de plateforme en métadonnées et formats TÉLÉCHARGEABLES (la
matière première de la chasse aux virales, production UGC). Elle demande à yt-dlp les métadonnées d'une vidéo canari
(archive.org « Big Buck Bunny », domaine public, permanente, sans mur anti-robot ni connexion) avec
« --dump-single-json » (métadonnées seules, aucun téléchargement répété du média : honnête et respectueux), puis pousse à
Gatus (tunnel gatus-vers-tour, 127.0.0.1:18090) success=true seulement si le titre attendu est là ET qu'il y a au moins
un format téléchargeable ET une durée réelle ; sinon success=false avec la raison. Gatus (VPS) lit ce battement,
Prometheus le scrape -> SLO yt-dlp-travail (slo/yt-dlp.yaml). 26 h sans battement = rouge (dead-man, fenêtre de la fiche).

Quand un extracteur casse (la plateforme change, yt-dlp vieillit), l'extraction échoue : c'est EXACTEMENT la panne que
cette sonde doit voir (rouge honnête), celle qui arrête la chasse aux virales. La logique de VÉRIFICATION
(extraction_ok) n'utilise que la bibliothèque standard, sur le dictionnaire JSON déjà rendu : testable hors ligne, sans
yt-dlp ni réseau. yt-dlp est appelé en sous-processus (jamais importé), donc l'import du module ne dépend d'aucun paquet
tiers (le test red/green tourne sans yt-dlp installé)."""
import json
import os
import re
import subprocess
import sys
import urllib.request

MIN_FORMATS = 1  # au moins un format téléchargeable = la vidéo est bien résolue
MIN_DUREE = 1    # une vraie vidéo a une durée (secondes)


def extraction_ok(infos, titre_attendu, min_formats=MIN_FORMATS, min_duree=MIN_DUREE):
    """(ok, raison) : vrai si les métadonnées yt-dlp portent le titre attendu (insensible à la casse) ET au moins un
    format téléchargeable ET une durée réelle.

    Prouve que yt-dlp a résolu la BONNE vidéo en formats téléchargeables, pas une page d'erreur ni un extracteur cassé."""
    if not isinstance(infos, dict):
        return False, "metadonnees absentes"
    titre = (infos.get("title") or "").strip()
    attendu = (titre_attendu or "").strip()
    formats = infos.get("formats") or []
    duree = infos.get("duration")
    if not titre:
        return False, "titre absent"
    if attendu and attendu.lower() not in titre.lower():
        return False, "titre inattendu (%r)" % titre[:40]
    if not isinstance(formats, list) or len(formats) < min_formats:
        return False, "aucun format telechargeable (%d < %d)" % (len(formats) if isinstance(formats, list) else 0, min_formats)
    if not isinstance(duree, (int, float)) or duree <= min_duree:
        return False, "duree absente ou nulle (%r)" % (duree,)
    return True, "titre=%r, %d formats, duree %ss" % (titre[:40], len(formats), int(duree))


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


def recupere(url, binaire, titre_attendu):
    """(ok, raison) : demande à yt-dlp les métadonnées de l'URL (--dump-single-json, aucun téléchargement du média) et
    vérifie qu'il a résolu la bonne vidéo en formats téléchargeables.

    yt-dlp est un sous-processus : binaire absent, code non nul ou JSON illisible = sonde rouge, avec la raison."""
    proc = subprocess.run(
        [binaire, "--dump-single-json", "--no-warnings", "--no-playlist", "--socket-timeout", "20", url],
        capture_output=True, text=True, timeout=90,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip().splitlines()
        return False, "yt-dlp-code-%s-%s" % (proc.returncode, detail[-1][:50] if detail else "")
    sortie = (proc.stdout or "").strip()
    if not sortie:
        return False, "sortie vide"
    infos = json.loads(sortie)
    return extraction_ok(infos, titre_attendu)


def main():
    url = os.environ.get("YTDLP_URL", "https://archive.org/details/BigBuckBunny_124")
    binaire = os.environ.get("YTDLP_BIN", os.path.expanduser("~/.local/bin/yt-dlp"))
    titre_attendu = os.environ.get("TITRE_ATTENDU", "Big Buck Bunny")
    gatus = os.environ.get("GATUS_URL", "http://127.0.0.1:18090")
    cle = os.environ.get("GATUS_CLE", "modules_canari-yt-dlp")
    token = os.environ.get("GATUS_TOKEN", "")
    try:
        ok, raison = recupere(url, binaire, titre_attendu)
    except Exception as e:  # noqa: BLE001 - toute panne (binaire, réseau, parsing) = sonde rouge, avec la raison
        ok, raison = False, "%s-%s" % (type(e).__name__, str(e)[:60])
    print("YTDLP_CANARI %s : %s (%s)" % ("OK" if ok else "ECHEC", raison, url))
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
