#!/usr/bin/env python3
"""Sonde de travail (canari) du module 178 (Instaloader, instaloader/instaloader) : pousse le battement Gatus
modules_canari-instaloader.

Lancée une fois par jour (heure de Toronto) par le job Nomad nomad/jobs/canari-instaloader.nomad.hcl, sur la tour. Elle
prouve le VRAI métier du module : un lien / profil Instagram PUBLIC donne, sur le disque, sa VIDÉO (.mp4 non vide) et sa
LÉGENDE (.txt) — la matière première de la chasse aux virales (étape source du flux Prefect reel, flux_reel.py). Elle
demande à Instaloader de télécharger un post vidéo public fixe dans un dossier jetable, puis pousse à Gatus (tunnel
gatus-vers-tour, 127.0.0.1:18090) success=true SEULEMENT si le dossier porte un .mp4 de plus de 100 ko ET un fichier de
légende, datés du passage ; sinon success=false avec la raison.

Identifiants (OpenBao, runtime seulement) : ig_user / ig_pass sont lus dans secret/data/fournisseurs/instaloader par
l'identité de charge Nomad (JWT, auth/jwt-nomad/login role instaloader, MÊME patron que coffre-web — AUCUN secret dans
l'image ni dans le job). S'ils sont là, la sonde ouvre une session authentifiée (sources « login-gated ») ; sinon elle
télécharge en ANONYME le post public. Le mot de passe n'est JAMAIS journalisé : on ne journalise que des NOMS de champs
et des LONGUEURS (masque()).

La logique de VÉRIFICATION (verdict) et le choix d'identité (choisir_identite) n'utilisent que la bibliothèque standard
sur le dossier déjà rendu : testables hors ligne, sans Instaloader, sans réseau, sans OpenBao (tests/test_instaloader_canari.py,
red/green). Instaloader est appelé en SOUS-PROCESSUS (jamais importé au niveau module), donc l'import de ce module ne
dépend d'aucun paquet tiers.

Quand Instagram bloque l'anonyme (mur anti-robot, 401/429) ou qu'Instaloader vieillit, le téléchargement échoue : c'est
EXACTEMENT la panne que cette sonde doit voir (rouge honnête), celle qui arrête la chasse aux virales. Tant qu'Ocyan n'a
pas déposé ig_user/ig_pass et que le rôle OpenBao instaloader n'est pas appliqué au vault vivant, la sonde tourne en
anonyme : elle prouve le public (plafond honnête 4.x), pas le login-gated.
"""
import glob
import json
import os
import re
import subprocess
import sys
import urllib.request

MIN_MP4_OCTETS = 100 * 1024  # 100 ko : une vraie vidéo, pas une vignette ni une page d'erreur
DELAI_S = 180  # délai du téléchargement ; sur un 429, Instaloader attend la fin du blocage et le dépasse


def masque(v):
    """Ne révèle jamais une valeur : seulement « présente, N car. » (jamais un secret dans un journal)."""
    return "presente, %d car." % len(v) if v else "(vide)"


def choisir_identite(creds):
    """(mode, user) : 'login' + username si ig_user ET ig_pass sont présents et non vides ; sinon 'anonyme'.

    Pur (aucun réseau) : décide, à partir des identifiants lus dans OpenBao, si la sonde télécharge en authentifié
    (sources login-gated) ou en anonyme (post public). Le mot de passe n'apparaît pas dans la valeur de retour."""
    if not isinstance(creds, dict):
        return "anonyme", ""
    user = (creds.get("ig_user") or "").strip()
    pwd = creds.get("ig_pass") or ""
    if user and pwd:
        return "login", user
    return "anonyme", ""


def verdict(dossier, min_octets=MIN_MP4_OCTETS):
    """(ok, raison) : vrai si le dossier porte au moins un .mp4 de plus de min_octets ET un fichier de légende (.txt).

    Prouve qu'Instaloader a bien rendu sur le disque la vidéo ET la légende d'un post, pas une page vide ni un blocage."""
    if not os.path.isdir(dossier):
        return False, "dossier absent"
    mp4 = [f for f in glob.glob(os.path.join(dossier, "**", "*.mp4"), recursive=True)
           if os.path.getsize(f) >= min_octets]
    txt = [f for f in glob.glob(os.path.join(dossier, "**", "*.txt"), recursive=True)
           if os.path.getsize(f) > 0]
    if not mp4:
        tous = glob.glob(os.path.join(dossier, "**", "*.mp4"), recursive=True)
        if tous:
            return False, "mp4 trop petit (%d o < %d)" % (max(os.path.getsize(f) for f in tous), min_octets)
        return False, "aucun .mp4 (video absente)"
    if not txt:
        return False, "legende absente (aucun .txt non vide)"
    return True, "mp4=%d o, legende OK" % max(os.path.getsize(f) for f in mp4)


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


# --------------------------------------------------------------------------- OpenBao (runtime seulement)
def _http_json(method, url, data=None, headers=None, timeout=20):
    hdr = {"Accept": "application/json"}
    if headers:
        hdr.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        hdr["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=hdr, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf-8")
    return json.loads(raw) if raw else {}


def lire_creds():
    """Lit ig_user / ig_pass dans OpenBao par l'identité de charge Nomad (JWT). {} si indisponible (anonyme).

    Ne journalise QUE des noms de champs et des longueurs, jamais une valeur. Toute panne (JWT absent, rôle non appliqué,
    secret pas encore déposé, réseau) = {} et message clair -> la sonde continue en anonyme."""
    addr = os.environ.get("OPENBAO_ADDR", "")
    if not addr:
        try:
            with open(os.environ.get("OPENBAO_ADDR_FICHIER", "/local/addr"), encoding="utf-8") as f:
                addr = f.read().strip()
        except OSError:
            addr = ""
    addr = (addr or "http://100.64.0.2:8200").rstrip("/")
    role = os.environ.get("OPENBAO_ROLE", "instaloader")
    mount = os.environ.get("OPENBAO_MOUNT", "secret")
    chemin = os.environ.get("OPENBAO_CHEMIN", "fournisseurs/instaloader")
    jwt_fichier = os.environ.get("OPENBAO_JWT", "/secrets/nomad_openbao.jwt")
    try:
        with open(jwt_fichier, encoding="utf-8") as f:
            jwt = f.read().strip()
        rep = _http_json("POST", "%s/v1/auth/jwt-nomad/login" % addr, {"role": role, "jwt": jwt})
        tok = (rep.get("auth") or {}).get("client_token", "")
        if not tok:
            print("OpenBao : login sans client_token (role=%s) -> anonyme" % role, file=sys.stderr)
            return {}
        rep = _http_json("GET", "%s/v1/%s/data/%s" % (addr, mount, chemin), headers={"X-Vault-Token": tok})
        champs = (rep.get("data") or {}).get("data") or {}
        print("OpenBao : creds lus (%s) : %s" % (chemin, ", ".join(
            "%s=%s" % (k, masque(str(champs.get(k, "")))) for k in ("ig_user", "ig_pass"))), file=sys.stderr)
        return {"ig_user": champs.get("ig_user", ""), "ig_pass": champs.get("ig_pass", "")}
    except Exception as e:  # noqa: BLE001 - toute panne = anonyme, jamais de secret dans le message
        print("OpenBao indisponible (%s) -> anonyme" % type(e).__name__, file=sys.stderr)
        return {}


def _session_login(user, pwd, dossier_session):
    """Ouvre une session Instaloader authentifiée et l'enregistre ; renvoie le fichier de session, ou '' si échec.

    Import d'instaloader LOCAL à la fonction : le module reste importable (et testable) sans le paquet."""
    try:
        import instaloader  # noqa: PLC0415 - import tardif volontaire (module testable sans le paquet)
    except Exception as e:  # noqa: BLE001
        print("instaloader non importable pour la session (%s)" % type(e).__name__, file=sys.stderr)
        return ""
    sess = os.path.join(dossier_session, "session")
    try:
        loader = instaloader.Instaloader(quiet=True, download_video_thumbnails=False, save_metadata=False)
        loader.login(user, pwd)
        loader.save_session_to_file(sess)
        return sess
    except Exception as e:  # noqa: BLE001 - login raté = retour anonyme, jamais le mot de passe dans le message
        print("session login echouee (%s) -> anonyme" % type(e).__name__, file=sys.stderr)
        return ""


def _lignes(*sorties):
    """Lignes de la première sortie non vide (TimeoutExpired rend des octets, ou None, même avec text=True)."""
    for s in sorties:
        t = s.decode("utf-8", "replace") if isinstance(s, bytes) else (s or "")
        if t.strip():
            return t.strip().splitlines()
    return []


def telecharge(dossier, creds, binaire, profil, shortcode, count):
    """Télécharge le post canari avec Instaloader (sous-processus). (ok, raison) via verdict() sur le dossier.

    Si ig_user/ig_pass présents : session authentifiée (--login + --sessionfile). Sinon anonyme. Instaloader absent,
    code non nul, délai dépassé = rouge avec la raison ; la sortie d'Instaloader va au journal (compte masqué)."""
    mode, user = choisir_identite(creds)
    args = [binaire, "--dirname-pattern", dossier, "--no-metadata-json", "--quiet"]
    if mode == "login":
        sess = _session_login(user, creds.get("ig_pass", ""), dossier)
        if sess:
            args += ["--login", user, "--sessionfile", sess]
        else:
            mode = "anonyme"
    if shortcode:
        args += ["--count", "1", "--", "-%s" % shortcode]
    else:
        args += ["--count", str(count), "--post-filter", "is_video", "--", profil]
    print("instaloader mode=%s cible=%s" % (mode, shortcode or profil), file=sys.stderr)
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=DELAI_S)
        echec = "instaloader-code-%s" % proc.returncode if proc.returncode != 0 else ""
        detail = _lignes(proc.stderr, proc.stdout)
    except subprocess.TimeoutExpired as e:
        echec = "delai-%ss" % DELAI_S
        detail = _lignes(e.stderr, e.stdout)
    if echec:
        if user:
            detail = [ligne.replace(user, "***") for ligne in detail]
        for ligne in detail[-20:]:
            print("instaloader | %s" % ligne[:300], file=sys.stderr)
        return False, "%s-%s" % (echec, _nettoie(detail[-1][:50] if detail else "sans-sortie"))
    return verdict(dossier)


def main():
    import tempfile
    profil = os.environ.get("INSTA_PROFIL", "nasa")
    shortcode = os.environ.get("INSTA_SHORTCODE", "").strip()
    count = int(os.environ.get("INSTA_COUNT", "1"))
    binaire = os.environ.get("INSTA_BIN", "instaloader")
    gatus = os.environ.get("GATUS_URL", "http://127.0.0.1:18090")
    cle = os.environ.get("GATUS_CLE", "modules_canari-instaloader")
    token = os.environ.get("GATUS_TOKEN", "")
    creds = lire_creds()
    with tempfile.TemporaryDirectory(prefix="insta-canari-") as dossier:
        try:
            ok, raison = telecharge(dossier, creds, binaire, profil, shortcode, count)
        except Exception as e:  # noqa: BLE001 - toute panne (binaire, reseau, parsing) = sonde rouge, avec la raison
            ok, raison = False, "%s-%s" % (type(e).__name__, str(e)[:60])
    print("INSTALOADER_CANARI %s : %s (%s)" % ("OK" if ok else "ECHEC", raison, shortcode or profil))
    if not token:
        print("GATUS_TOKEN absent : battement non pousse", file=sys.stderr)
        return 0
    try:
        code = pousse(gatus, cle, token, ok, "" if ok else raison)
        print("battement pousse (%s), code HTTP %s" % ("vert" if ok else "rouge", code))
    except Exception as e:  # noqa: BLE001
        print("battement non envoye : %s" % e, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
