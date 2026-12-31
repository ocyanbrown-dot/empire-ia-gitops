#!/usr/bin/env python3
"""Sonde de travail (canari) du module 181 (auto-subtitle) : pousse le battement Gatus modules_sous-titres-canari.

Lancée toutes les 6 h (heure de Toronto) par le job Nomad raw_exec nomad/jobs/canari-autosub.nomad.hcl, sur la tour,
avec le Python du venv officiel autosub (roles/outils_utilisateur, faster-whisper tiny int8). Elle prouve le VRAI métier
du module : un extrait audio à PAROLE CONNUE (fixture 16 kHz mono, domaine public) est transcrit par Whisper en segments
HORODATÉS dont le texte contient les mots dits. Battement VERT poussé à Gatus (tunnel gatus-vers-tour, 127.0.0.1:18090)
success=true SEULEMENT si la transcription contient chaque phrase témoin ET qu'au moins un segment porte un horodatage
(start < end) — c'est un vrai sous-titre, pas un .srt vide ni du bruit ; sinon success=false avec la raison. Gatus (VPS)
lit ce battement, Prometheus le scrape -> SLO auto-subtitle-travail (slo/auto-subtitle.yaml). 26 h sans battement = rouge.

Tout tourne HORS LIGNE sur la tour : le modèle Whisper tiny (4 fichiers, sommes figées) et la fixture audio sont posés
par le rôle outils_utilisateur ; WhisperModel charge en local_files_only (aucun appel réseau, aucun jeton HF). La fixture
est lue par la bibliothèque standard `wave` puis passée à transcribe() en tableau numpy : aucun PyAV, aucun ffmpeg (faster-
whisper 1.2.1 casse av.open sur av 19 ; passer un tableau évite ce chemin).

La logique de VÉRIFICATION (verdict) n'utilise que la bibliothèque standard : testable hors ligne, sans faster-whisper.
La transcription (numpy, faster_whisper) est importée paresseusement dans transcrire(), donc l'import du module ne dépend
d'aucun paquet tiers (le test red/green tourne sans faster-whisper installé).
"""
import os
import re
import sys
import unicodedata
import urllib.request

# Phrases témoins par défaut, tirées de la fixture (discours public JFK, domaine public) : « ...ask not what your
# country can do for you... ». Robuste pour Whisper tiny ; surchargeable par l'env AUTOSUB_PHRASES (séparateur « || »).
PHRASES = ["ask not what your country"]


def _norm(texte):
    """Minuscule, sans accents, ponctuation réduite à une espace : comparaison de texte robuste et déterministe."""
    s = unicodedata.normalize("NFKD", str(texte)).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-z0-9]+", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def verdict(texte, segments, phrases=PHRASES):
    """(ok, raison) : vrai si la transcription contient CHAQUE phrase témoin ET au moins un segment horodaté.

    Prouve que Whisper a produit un VRAI sous-titre du bon contenu (les mots dits) avec un horodatage, pas un .srt vide
    ni du bruit. `segments` = liste de (start, end) en secondes."""
    t = _norm(texte)
    if not t:
        return False, "transcription vide"
    manquants = [p for p in phrases if _norm(p) and _norm(p) not in t]
    if manquants:
        return False, "phrase temoin absente: " + " | ".join(manquants)
    horodates = [s for s in (segments or []) if s and len(s) >= 2 and float(s[1]) > float(s[0])]
    if not horodates:
        return False, "aucun segment horodate (start < end)"
    return True, "sous-titres %d segments horodates, phrases temoins presentes" % len(horodates)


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


def transcrire(modele_dir, fixture, langue="en"):
    """(texte, segments) : lit la fixture WAV 16 kHz mono (stdlib wave), transcrit avec le modèle Whisper tiny local.

    numpy et faster_whisper sont importés ici (paresseux) : jamais chargés au niveau module, et un échec d'import compte
    comme sonde rouge, avec la raison. local_files_only : 100 % hors ligne, aucun appel HF."""
    import wave

    import numpy as np
    from faster_whisper import WhisperModel

    with wave.open(fixture) as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        raw = w.readframes(w.getnframes())
    if sr != 16000:
        raise RuntimeError("fixture %d Hz, attendu 16000" % sr)
    audio = np.frombuffer(raw, dtype="<i2").astype("float32") / 32768.0
    if ch > 1:
        audio = audio.reshape(-1, ch).mean(axis=1)
    modele = WhisperModel(modele_dir, device="cpu", compute_type="int8", local_files_only=True)
    segs, _info = modele.transcribe(audio, language=langue, beam_size=1, temperature=0.0)
    segs = list(segs)
    texte = " ".join(s.text for s in segs).strip()
    segments = [(float(s.start), float(s.end)) for s in segs]
    return texte, segments


def main():
    modele = os.environ.get("AUTOSUB_MODELE", "/home/godadmin/.local/share/faster-whisper/tiny")
    fixture = os.environ.get("AUTOSUB_FIXTURE", "/home/godadmin/.local/share/faster-whisper/autosub_fixture16.wav")
    langue = os.environ.get("AUTOSUB_LANGUE", "en")
    env_phrases = os.environ.get("AUTOSUB_PHRASES", "")
    phrases = [p for p in env_phrases.split("||") if p.strip()] or PHRASES
    gatus = os.environ.get("GATUS_URL", "http://127.0.0.1:18090")
    cle = os.environ.get("GATUS_CLE", "modules_sous-titres-canari")
    token = os.environ.get("GATUS_TOKEN", "")
    try:
        texte, segments = transcrire(modele, fixture, langue)
        ok, raison = verdict(texte, segments, phrases)
    except Exception as e:  # noqa: BLE001 - toute panne (import, lecture, transcription) = sonde rouge, avec la raison
        ok, raison = False, "%s-%s" % (type(e).__name__, str(e)[:60])
    print("AUTOSUB_CANARI %s : %s" % ("OK" if ok else "ECHEC", raison))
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
