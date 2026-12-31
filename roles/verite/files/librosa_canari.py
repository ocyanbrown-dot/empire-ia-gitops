#!/usr/bin/env python3
"""Sonde de travail (canari) du module 180 (librosa, librosa/librosa) : pousse le battement Gatus modules_canari-librosa.

Lancée toutes les 6 h (heure de Toronto) par le job Nomad raw_exec nomad/jobs/canari-librosa.nomad.hcl, sur la tour,
avec le Python du venv officiel librosa (roles/outils_utilisateur, {{ librosa_venv }}). Elle prouve le VRAI métier du
module : un clip audio de tempo connu est mesuré au bon tempo. Elle synthétise un clip de clics à CIBLE_BPM sur
DUREE_S secondes avec librosa.clicks, estime le tempo avec librosa.beat.beat_track, puis pousse à Gatus (tunnel
gatus-vers-tour, 127.0.0.1:18090) success=true seulement si le tempo mesuré est à TOLERANCE_BPM près de la cible ET
qu'au moins un battement a été trouvé ; sinon success=false avec la raison. Gatus (VPS) lit ce battement, Prometheus
le scrape -> SLO librosa-travail (slo/librosa.yaml). 26 h sans battement = rouge (dead-man, fenêtre de la fiche).

Pourquoi 128 BPM et pas 120 : l'estimateur de tempo de librosa 0.11 cale ses réponses sur une grille logarithmique
(..., 123.05, 129.20, 136.0, ...). 128 BPM y tombe à 129.20 (écart +1.20, dans ±2) ; 120 tomberait à 117.45 (écart
-2.55, hors ±2). 128 BPM est aussi le tempo court-format canonique (UGC/TikTok). La cible colle donc à la fois à la
résolution réelle de l'outil et au métier : la tolérance de ±2 n'est pas élargie, c'est la cible qui est honnête.

La logique de VÉRIFICATION (tempo_ok) n'utilise que la bibliothèque standard : testable hors ligne, sans librosa. La
synthèse + l'estimation (librosa, numpy) sont importées paresseusement dans analyse(), donc l'import du module ne
dépend d'aucun paquet tiers (le test red/green tourne sans librosa installé).
"""
import os
import re
import sys
import urllib.request

CIBLE_BPM = 128.0
TOLERANCE_BPM = 2.0
DUREE_S = 30.0


def tempo_ok(tempo, battements, cible=CIBLE_BPM, tol=TOLERANCE_BPM):
    """(ok, raison) : vrai si le tempo mesuré est à `tol` près de `cible` ET qu'au moins un battement a été trouvé.

    Prouve que librosa a mesuré le BON tempo sur le clip de tempo connu, pas une valeur au hasard ni un silence."""
    if tempo is None:
        return False, "tempo absent"
    if battements is None or battements < 1:
        return False, "aucun battement"
    ecart = abs(float(tempo) - cible)
    if ecart > tol:
        return False, "tempo %.2f hors cible %.0f+-%.0f (ecart %.2f)" % (tempo, cible, tol, ecart)
    return True, "tempo %.2f (cible %.0f+-%.0f, %d battements)" % (tempo, cible, tol, battements)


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


def analyse(cible=CIBLE_BPM, tol=TOLERANCE_BPM, duree=DUREE_S):
    """(ok, raison) : synthétise un clip de clics à `cible` BPM et vérifie le tempo mesuré par librosa.

    numpy et librosa sont importés ici (paresseux) : grosse dépendance (numba) jamais chargée au niveau module, et
    l'échec d'import compte comme sonde rouge, avec la raison. Signal déterministe : 128 BPM -> tempo mesuré 129.20."""
    import numpy as np
    import librosa  # noqa: F401  # jamais importé au niveau module (le test red/green tourne sans librosa installé)

    sr = 22050
    periode = 60.0 / cible
    temps = np.arange(0.0, duree, periode)
    y = librosa.clicks(times=temps, sr=sr, click_duration=0.1, length=int(duree * sr))
    tempo, battements = librosa.beat.beat_track(y=y, sr=sr)
    tempo = float(np.atleast_1d(tempo).ravel()[0])
    n = int(len(np.atleast_1d(battements)))
    return tempo_ok(tempo, n, cible, tol)


def main():
    cible = float(os.environ.get("CIBLE_BPM", CIBLE_BPM))
    tol = float(os.environ.get("TOLERANCE_BPM", TOLERANCE_BPM))
    duree = float(os.environ.get("DUREE_S", DUREE_S))
    gatus = os.environ.get("GATUS_URL", "http://127.0.0.1:18090")
    cle = os.environ.get("GATUS_CLE", "modules_canari-librosa")
    token = os.environ.get("GATUS_TOKEN", "")
    try:
        ok, raison = analyse(cible, tol, duree)
    except Exception as e:  # noqa: BLE001 - toute panne (import, synthèse, estimation) = sonde rouge, avec la raison
        ok, raison = False, "%s-%s" % (type(e).__name__, str(e)[:60])
    print("LIBROSA_CANARI %s : %s" % ("OK" if ok else "ECHEC", raison))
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
