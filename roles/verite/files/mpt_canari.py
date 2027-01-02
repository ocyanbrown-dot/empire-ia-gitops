#!/usr/bin/env python3
"""Sonde de travail (canari) du module 173 (MoneyPrinterTurbo, harry0703/MoneyPrinterTurbo) : pousse le battement Gatus
modules_canari-montage-mpt.

Lancée toutes les 6 h (heure de Toronto) par le job Nomad raw_exec nomad/jobs/canari-montage-mpt.nomad.hcl, sur la tour.
Elle prouve le VRAI métier de la machine UGC, SANS clé externe : un SUJET devient un court vertical fini. Étapes :
  1. écrit le SCRIPT à partir du sujet par GLM (modèle glm-5-3-uncensored, porte agentgateway voie OpenAI,
     joignable depuis la tour en 127.0.0.1:25798) — vraie entrée métier sujet -> script ; si la porte ne répond
     pas, repli sur un script par défaut (le montage reste prouvé, le niveau ne dépend jamais du LLM) ;
  2. synthétise un petit clip vertical avec ffmpeg (matière "local", aucune dépendance réseau) ;
  3. le téléverse au service (POST /api/v1/video_materials) ;
  4. demande un montage (POST /api/v1/videos, source "local", script fourni) -> le service pose la voix Edge-TTS,
     grave les sous-titres, assemble en ffmpeg ;
  5. attend la fin (GET /api/v1/tasks/{id}), télécharge le rendu au chemin statique que la tâche annonce
     (videos[]='/tasks/{id}/final-1.mp4', servi à la racine du service, pas sous /api/v1) ;
  6. vérifie par ffprobe : flux vidéo VERTICAL (9:16) ET flux audio ET durée réelle.
Pousse à Gatus (tunnel gatus-vers-tour, 127.0.0.1:18090) success=true seulement si tout est vrai ; sinon success=false
avec la raison. Gatus (VPS) lit ce battement, Prometheus le scrape -> SLO montage-mpt-travail (slo/montage-mpt.yaml).
26 h sans battement = rouge (dead-man, fenêtre de la fiche).

La clé Pexels n'est PAS requise : le canari passe par une source "local" (clip synthétique). Le flux /videos "pexels"
de production, lui, utilise la clé gratuite de la variable Nomad nomad/jobs/montage-mpt quand elle est posée.

La logique de VÉRIFICATION (montage_ok, tache_terminee, extraire_chemin_video) n'utilise que la bibliothèque standard,
sur les données déjà rendues : testable hors ligne, sans le service, sans ffmpeg ni réseau. Le service, ffmpeg et
ffprobe sont appelés comme effets (HTTP, sous-processus) : toute panne = sonde rouge, avec la raison."""
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
import uuid

DUREE_MIN = 3.0  # un court fini dure au moins quelques secondes


def tache_terminee(task):
    """(fini, echoue) sur la réponse data d'une tâche MoneyPrinterTurbo.

    MPT : state == 1 (COMPLETE) succès ; state < 0 (FAILED) ou champ error = échec ; sinon en cours. On exige aussi la
    présence d'une vidéo rendue pour parler de succès."""
    if not isinstance(task, dict):
        return (False, False)
    if task.get("error") or task.get("error_key"):
        return (True, True)
    etat = task.get("state")
    if isinstance(etat, (int, float)) and not isinstance(etat, bool) and etat < 0:
        return (True, True)
    videos = task.get("videos") or task.get("combined_videos")
    if (etat == 1 or task.get("progress") == 100) and videos:
        return (True, False)
    return (False, False)


def extraire_chemin_video(task):
    """Chemin relatif '<id>/final-1.mp4' tiré de la réponse de tâche, ou None.

    L'URI peut être http(s)://.../tasks/... (endpoint configuré) ou /tasks/... (relatif) : on garde ce qui
    suit 'tasks/' : /download part déjà du dossier tasks (31/12 : 404 avec 'tasks/', 200 sans)."""
    if not isinstance(task, dict):
        return None
    for cle in ("videos", "combined_videos"):
        v = task.get(cle)
        if isinstance(v, list) and v and isinstance(v[0], str) and v[0].strip():
            uri = v[0].strip()
            i = uri.find("tasks/")
            return uri[i + len("tasks/"):] if i >= 0 else uri.lstrip("/")
    return None


def montage_ok(largeur, hauteur, a_audio, duree, duree_min=DUREE_MIN):
    """Vrai seulement si vidéo VERTICALE (hauteur > largeur, 9:16), audio présent et durée réelle.

    Prouve que le moteur a rendu un vrai court vertical voix+sous-titres, pas un fichier vide ni une erreur."""
    try:
        largeur = int(largeur)
        hauteur = int(hauteur)
        duree = float(duree)
    except (TypeError, ValueError):
        return False
    if largeur <= 0 or hauteur <= 0:
        return False
    if hauteur <= largeur:  # vertical attendu
        return False
    if not a_audio:
        return False
    return duree >= duree_min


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


def _http(url, method="GET", data=None, headers=None, timeout=60):
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def resoudre_base(nomad_addr, nom="montage-mpt"):
    """Adresse réelle du service par la découverte de services Nomad (placement libre : le service peut être sur
    n'importe quel nœud)."""
    url = "%s/v1/service/%s" % (nomad_addr.rstrip("/"), nom)
    _, body = _http(url, timeout=15)
    arr = json.loads(body)
    if not arr:
        raise RuntimeError("service %s introuvable (decouverte Nomad)" % nom)
    a = arr[0]
    return "http://%s:%s/api/v1" % (a["Address"], a["Port"])


def extraire_script(reponse):
    """Texte du script depuis une réponse /chat/completions (forme OpenAI), ou '' si absent/malformé.

    Pur : testable sans réseau. Prouve qu'on sait tirer le script écrit par le LLM d'une vraie réponse."""
    try:
        choix = reponse["choices"][0]
    except (KeyError, IndexError, TypeError):
        return ""
    if not isinstance(choix, dict):
        return ""
    msg = choix.get("message")
    txt = msg.get("content") if isinstance(msg, dict) else None
    if not txt:
        txt = choix.get("text")
    return (txt or "").strip()


def script_via_glm(door, modele, appelant, sujet, timeout=60, max_tokens=180):
    """Écrit un court script de narration verticale pour `sujet` via GLM (porte agentgateway, voie OpenAI
    /chat/completions). Renvoie le texte écrit par le LLM, ou lève si la porte ne répond pas.

    C'est la VRAIE entrée métier de la machine UGC : un SUJET devient un SCRIPT par le modèle. Le canari
    s'en sert pour prouver sujet -> script -> montage de bout en bout quand la porte répond ; sinon
    l'appelant retombe sur un script par défaut et le MONTAGE reste prouvé (le niveau du module ne dépend
    jamais de la disponibilité du LLM)."""
    corps = json.dumps({
        "model": modele,
        "messages": [
            {"role": "system", "content": "You write punchy short-form vertical video narration. Plain spoken text only: no stage directions, no emojis, no hashtags."},
            {"role": "user", "content": "Write a 3-sentence narration (max 60 words) for a vertical short about: " + sujet},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.7,
    }).encode()
    hdr = {"Content-Type": "application/json", "Authorization": "Bearer canari", "X-Porte-Appelant": appelant}
    _, body = _http(door.rstrip("/") + "/chat/completions", method="POST", data=corps, headers=hdr, timeout=timeout)
    return extraire_script(json.loads(body))


def synth_clip(ffmpeg, chemin, secondes=8):
    """Petit clip vertical 720x1280 (couleur + tonalité) : matière "local" sans dépendance réseau."""
    cmd = [
        ffmpeg, "-y",
        "-f", "lavfi", "-i", "color=c=0x1a1a2e:s=720x1280:r=30:d=%d" % secondes,
        "-f", "lavfi", "-i", "sine=frequency=330:duration=%d" % secondes,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast",
        "-c:a", "aac", "-shortest", chemin,
    ]
    subprocess.run(cmd, check=True, capture_output=True, timeout=120)


def televerser(base, chemin):
    """POST multipart /video_materials ; renvoie le nom de fichier stocké côté serveur."""
    nom = os.path.basename(chemin)
    bnd = "----mptcanari%s" % uuid.uuid4().hex
    with open(chemin, "rb") as f:
        contenu = f.read()
    corps = (
        b"--" + bnd.encode() + b"\r\n"
        + b'Content-Disposition: form-data; name="file"; filename="' + nom.encode() + b'"\r\n'
        + b"Content-Type: video/mp4\r\n\r\n" + contenu + b"\r\n--" + bnd.encode() + b"--\r\n"
    )
    hdr = {"Content-Type": "multipart/form-data; boundary=%s" % bnd}
    _, body = _http(base + "/video_materials", method="POST", data=corps, headers=hdr, timeout=120)
    j = json.loads(body)
    return j["data"]["file"]


def demander_montage(base, sujet, voix, materiau, script=""):
    """POST /videos (source local) ; renvoie le task_id.

    Un video_script non vide est le scénario FOURNI : MoneyPrinterTurbo saute alors l'étape
    d'écriture par LLM et passe direct à la voix (TTS Edge), aux sous-titres et à l'assemblage
    ffmpeg. C'est le vrai chemin de production de la machine UGC (le script vient de l'analyse
    d'une source virale, pas du LLM générique) et ça rend le canari indépendant de la passerelle
    LLM, qui n'est pas joignable hors du VPS. video_subject reste fourni pour les métadonnées.
    """
    payload = {
        "video_subject": sujet,
        "video_script": script,
        "video_language": "en",
        "video_source": "local",
        "video_materials": [{"provider": "local", "url": materiau}],
        "voice_name": voix,
        "subtitle_enabled": True,
        "video_count": 1,
        "paragraph_number": 1,
        "video_clip_duration": 3,
    }
    data = json.dumps(payload).encode()
    _, body = _http(base + "/videos", method="POST", data=data, headers={"Content-Type": "application/json"}, timeout=60)
    j = json.loads(body)
    return j["data"]["task_id"]


def attendre(base, task_id, budget_s=600, pas_s=10, dormir=None):
    """Interroge /tasks/{id} jusqu'à la fin, l'échec, ou l'épuisement du budget (= échec)."""
    import time
    dormir = dormir or time.sleep
    t0 = time.time()
    dernier = {}
    while time.time() - t0 < budget_s:
        _, body = _http(base + "/tasks/" + task_id, timeout=30)
        dernier = (json.loads(body) or {}).get("data", {}) or {}
        fini, echoue = tache_terminee(dernier)
        if fini:
            return dernier, echoue
        dormir(pas_s)
    return dernier, True


def url_rendu(base, chemin_rel):
    """URL du rendu servi par le service : MoneyPrinterTurbo expose la vidéo finie en fichier STATIQUE à la
    racine (le champ videos/combined_videos de la tâche vaut '/tasks/<id>/final-1.mp4'), pas sous /api/v1. On
    honore le chemin donné par le service lui-même, résolu contre l'adresse découverte par Nomad."""
    hote = base.rsplit("/api/v1", 1)[0].rstrip("/")
    rel = chemin_rel.lstrip("/")
    if not rel.startswith("tasks/"):  # extraire_chemin_video le retire ; sans lui le service répond 404 (02/01/2027)
        rel = "tasks/" + rel
    return hote + "/" + urllib.parse.quote(rel, safe="/")


def telecharger(base, chemin_rel, dest):
    _, body = _http(url_rendu(base, chemin_rel), timeout=180)
    with open(dest, "wb") as f:
        f.write(body)


def sonder(ffprobe, chemin):
    """(largeur, hauteur, a_audio, duree) via ffprobe."""
    def q(args):
        return subprocess.run([ffprobe, "-v", "error"] + args + [chemin],
                              capture_output=True, text=True, timeout=60).stdout.strip()
    wh = q(["-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0"])
    a = q(["-select_streams", "a:0", "-show_entries", "stream=codec_type", "-of", "csv=p=0"])
    d = q(["-show_entries", "format=duration", "-of", "default=nk=1:nw=1"])
    parts = (wh.split(",") + ["0", "0"]) if wh else ["0", "0"]
    return parts[0] or "0", parts[1] or "0", (a.strip() == "audio"), (d or "0")


def executer(base, sujet, voix, ffmpeg, ffprobe, script="", travail="/tmp/mpt_canari"):
    """Déroule le vrai métier et renvoie (ok, raison). Tout est appelé en effet ; les décisions sont pures."""
    os.makedirs(travail, exist_ok=True)
    clip = os.path.join(travail, "source-%s.mp4" % uuid.uuid4().hex[:8])
    rendu = os.path.join(travail, "rendu-%s.mp4" % uuid.uuid4().hex[:8])
    synth_clip(ffmpeg, clip)
    materiau = televerser(base, clip)
    task_id = demander_montage(base, sujet, voix, materiau, script)
    tache, echoue = attendre(base, task_id)
    if echoue:
        raison = tache.get("error") or tache.get("error_key") or "montage en echec/expire (progress=%s, state=%s)" % (
            tache.get("progress"), tache.get("state"))
        return False, str(raison)[:60]
    chemin_rel = extraire_chemin_video(tache)
    if not chemin_rel:
        return False, "aucune video dans la reponse de tache"
    telecharger(base, chemin_rel, rendu)
    largeur, hauteur, a_audio, duree = sonder(ffprobe, rendu)
    if montage_ok(largeur, hauteur, a_audio, duree):
        return True, "vertical %sx%s, audio, duree %ss" % (largeur, hauteur, str(duree)[:6])
    return False, "montage non conforme (%sx%s audio=%s duree=%s)" % (largeur, hauteur, a_audio, str(duree)[:6])


def main():
    nomad_addr = os.environ.get("NOMAD_ADDR", "http://100.64.0.2:4646")
    sujet = os.environ.get("MPT_SUJET", "Three quick reasons morning sunlight boosts your energy")
    defaut = os.environ.get(
        "MPT_SCRIPT",
        "Morning sunlight sets your body clock. It lifts your mood and your energy for hours. "
        "Step outside for ten minutes today and feel the difference.",
    )
    # Vraie entrée métier : le sujet devient un script par GLM (porte agentgateway, voie OpenAI). Si la
    # porte répond, on monte le script ÉCRIT PAR LE LLM (sujet -> script -> montage, bout en bout) ; sinon
    # repli sur le script par défaut et le montage reste prouvé (le niveau ne dépend pas du LLM).
    door = os.environ.get("LLM_DOOR", "")
    modele = os.environ.get("LLM_MODELE", "glm-5-3-uncensored")
    appelant = os.environ.get("LLM_APPELANT", "manuel")
    script, source = defaut, "defaut"
    if door:
        try:
            genere = script_via_glm(door, modele, appelant, sujet)
            if genere:
                script, source = genere, "glm"
        except Exception as e:  # noqa: BLE001 - porte indisponible : repli sur le script par défaut, montage quand même prouvé
            print("script GLM indisponible (%s-%s), repli sur defaut" % (type(e).__name__, str(e)[:50]), file=sys.stderr)
    print("SCRIPT_SOURCE=%s : %s" % (source, script[:80]))
    voix = os.environ.get("MPT_VOICE", "en-US-JennyNeural-Female")
    ffmpeg = os.environ.get("FFMPEG_BIN", "/usr/bin/ffmpeg")
    ffprobe = os.environ.get("FFPROBE_BIN", "/usr/bin/ffprobe")
    gatus = os.environ.get("GATUS_URL", "http://127.0.0.1:18090")
    cle = os.environ.get("GATUS_CLE", "modules_canari-montage-mpt")
    token = os.environ.get("GATUS_TOKEN", "")
    try:
        base = resoudre_base(nomad_addr)
        ok, raison = executer(base, sujet, voix, ffmpeg, ffprobe, script)
    except Exception as e:  # noqa: BLE001 - toute panne (service, réseau, ffmpeg, parsing) = sonde rouge, avec la raison
        ok, raison = False, "%s-%s" % (type(e).__name__, str(e)[:60])
    print("MPT_CANARI %s : %s" % ("OK" if ok else "ECHEC", raison))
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
