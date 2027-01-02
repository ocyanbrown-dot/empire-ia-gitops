# Outillage « coffre-web » (#229/#179) : page web « Autoriser » zéro-coller pour Meta/Instagram.
# Ocyan remplit secret/data/fournisseurs/instagram-meta/* SANS copier-coller de jeton et SANS qu'aucun secret ne
# transite par le chat ni par un journal. C'est l'équivalent web du wizard SSH coffre_assistant.sh (passation 31/12,
# point 2). Deux étapes : (1) formulaire masqué app_id/app_secret -> fournisseurs/instagram-meta/app ; (2) par persona,
# bouton « Autoriser » -> Facebook Login (OAuth2) -> le callback échange le code contre un jeton LONG, lit les ID
# non-secrets (ig_business_id, page_id) et écrit {access_token, ig_business_id, page_id}. app_secret et access_token
# ne sont JAMAIS affichés ni journalisés (on ne journalise que des noms de champs et des longueurs).
#
# Auth coffre : RÉUTILISE le patron depot-cles (identité de charge Nomad -> auth/jwt-nomad/login -> policy
# create/update/read sur secret/data/fournisseurs/*). Ici l'app appelle l'API HTTP d'OpenBao avec le JWT de charge
# (identity openbao, aud=openbao) et le rôle coffre-web, comme bao agent + role depot-cles dans coffre_assistant.sh —
# aucune auth réinventée. Le rôle coffre-web (openbao.nomad.hcl, MÊME policy depot-cles) est à appliquer une fois sur le
# vault vivant via le job openbao-administration (le bloc initialize ne rejoue qu'au bootstrap — docs/COFFRE_META_OAUTH.md).
# Tant que le rôle n'existe pas, la page SERT quand même (l'écriture échoue proprement, rien n'est perdu).
#
# Réseau host sur la tour, lié à 100.64.0.2 (maillage) : les appareils tailnet d'Ocyan (dont son iPhone) atteignent
# http://100.64.0.2:8277 directement. L'étape 1 (app_id/app_secret) marche ainsi dès maintenant. L'étape 2 (OAuth)
# exige un redirect_uri HTTPS que le NAVIGATEUR d'Ocyan atteint : voir COFFRE_PUBLIC_URL et docs/COFFRE_META_OAUTH.md
# (l'exposition HTTPS n'est pas bâtie ici — aucun tunnel neuf ; étape documentée, à brancher par le lead/Ocyan).
#
# stdlib Python seule (aucune dépendance pip) ; image python:slim déjà figée et présente sur la tour (rsshub-flux).
locals {
  # renovate: datasource=docker depName=python
  # même empreinte que rsshub-flux / reequilibreur (image officielle python:3.12-slim figée) : déjà présente sur la tour.
  python_image = "3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
}

job "coffre-web" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 30

  group "coffre" {
    count = 1

    # contrainte : OpenBao n'écoute que sur le maillage de la tour (100.64.0.2:8200) et Ocyan atteint la page par le maillage ; le plafond VPS 55 % écarte le VPS
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    service {
      name     = "coffre-web"
      provider = "nomad"
      port     = "8277"
      address  = "100.64.0.2"
      tags     = ["outillage", "coffre", "meta-oauth"]

      # /healthz : 200 dès que le serveur répond. Ce n'est PAS un module métier SLO (outillage) : pas de fiche
      # SLO_MODULES.json ni de sonde de travail ; ce check sert seulement à Nomad pour relancer un serveur mort.
      check {
        type     = "http"
        path     = "/healthz"
        interval = "30s"
        timeout  = "5s"
        check_restart {
          limit = 5
          grace = "60s"
        }
      }
    }

    update {
      max_parallel      = 1
      health_check      = "checks"
      min_healthy_time  = "15s"
      healthy_deadline  = "3m"
      progress_deadline = "6m"
      auto_revert       = true
    }

    restart {
      attempts = 3
      interval = "30m"
      delay    = "20s"
      mode     = "delay"
    }

    task "web" {
      identity {
        name        = "passerelle"
        aud         = ["empire-passerelle"]
        env         = true
        file        = true
        ttl         = "720h"
        change_mode = "restart"
      }

      template {
        destination = "secrets/passerelle.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        OPENAI_API_KEY={{ env "NOMAD_TOKEN_passerelle" }}
        ANTHROPIC_AUTH_TOKEN={{ env "NOMAD_TOKEN_passerelle" }}
        {{- if nomadVarExists "nomad/jobs" }}{{ with nomadVar "nomad/jobs" }}
        OPENAI_BASE_URL={{ .openai_base_url }}
        ANTHROPIC_BASE_URL={{ .anthropic_base_url }}
        {{- end }}{{ end }}
        EOT
      }
      driver       = "docker"
      kill_timeout = "15s"

      # Identité de charge Nomad présentée à OpenBao (même aud « openbao » que depot-cles) : le fichier
      # /secrets/nomad_openbao.jwt est lu par l'app pour auth/jwt-nomad/login (role coffre-web, policy depot-cles).
      identity {
        name = "openbao"
        aud  = ["openbao"]
        file = true
        ttl  = "1h"
      }

      config {
        image        = "python:${local.python_image}"
        network_mode = "host"
        command      = "python3"
        args         = ["-u", "/local/coffre_web.py"]
      }

      env {
        COFFRE_BIND         = "100.64.0.2"
        COFFRE_PORT         = "8277"
        COFFRE_ROLE         = "coffre-web"
        COFFRE_JWT          = "/secrets/nomad_openbao.jwt"
        COFFRE_ADDR_FICHIER = "/local/addr"
        COFFRE_MOUNT        = "secret"
        COFFRE_BASE         = "fournisseurs/instagram-meta"
        COFFRE_PERSONAS     = "grace-blair,nicole-jacques,wowproductsclub"
        COFFRE_GRAPH_VER    = "v21.0"
      }

      # URL publique HTTPS (redirect_uri Meta = <url>/callback). Déposée HORS dépôt dans la variable Nomad
      # « nomad/jobs/coffre-web » (clé public_url) quand l'exposition HTTPS existe ; jamais commitée. nomadVarExists
      # garde le démarrage même variable absente (étape 2 en attente, étape 1 déjà fonctionnelle). change_mode=restart :
      # dès que l'URL est posée, la tâche redémarre et les boutons « Autoriser » s'activent.
      template {
        destination = "secrets/public.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        {{- if nomadVarExists "nomad/jobs/coffre-web" }}{{ with nomadVar "nomad/jobs/coffre-web" }}
        COFFRE_PUBLIC_URL={{ .public_url }}
        {{- end }}{{ end }}
        EOT
      }

      # Adresse d'OpenBao par le maillage (service discovery, liaison any-to-any #1027) plutôt qu'en dur.
      template {
        destination = "local/addr"
        change_mode = "restart"
        data        = <<-EOT
        {{ range nomadService "openbao" }}http://{{ .Address }}:{{ .Port }}{{ end }}
        EOT
      }

      # L'app (stdlib seule). Délimiteurs [[[ ]]] : le code n'en contient aucun, donc il est copié verbatim (aucun rendu).
      template {
        destination     = "local/coffre_web.py"
        change_mode     = "restart"
        left_delimiter  = "[[["
        right_delimiter = "]]]"
        data            = <<COFFREPY
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Page « Autoriser » zéro-coller pour Meta/Instagram -> coffre OpenBao.

But : Ocyan remplit secret/data/fournisseurs/instagram-meta/* SANS copier-coller de
jeton et SANS qu'aucun secret ne transite par le chat ni par un journal.

  1. Setup (une fois) : formulaire masque (app_id + app_secret de l'app Meta)
     -> ecrit fournisseurs/instagram-meta/app. app_secret = SECRET (jamais journalise,
     jamais re-affiche).
  2. Par persona : bouton « Autoriser » -> Facebook Login (OAuth2, scopes de publication
     Instagram) -> le callback echange le code contre un jeton LONG, recupere les ID
     NON-secrets (ig_business_id, page_id) et ecrit
     fournisseurs/instagram-meta/<persona> = {access_token, ig_business_id, page_id}.

Auth coffre : identite de charge Nomad (JWT) -> auth/jwt-nomad/login role depot-cles
(meme methode/role que coffre_assistant.sh ; ici par l'API HTTP d'OpenBao). AUCUN secret
OpenBao dans l'image ni dans le job.

stdlib seulement. Aucune valeur de secret n'est jamais ecrite dans un log : on ne journalise
que des NOMS de champs et des LONGUEURS.
"""
import base64
import hashlib
import html
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# --------------------------------------------------------------------------- config
BIND = os.environ.get("COFFRE_BIND", "127.0.0.1")
PORT = int(os.environ.get("COFFRE_PORT", "8277"))
ROLE = os.environ.get("COFFRE_ROLE", "depot-cles")
JWT_FICHIER = os.environ.get("COFFRE_JWT", "/secrets/nomad_openbao.jwt")
ADDR_FICHIER = os.environ.get("COFFRE_ADDR_FICHIER", "/local/addr")
OPENBAO_ADDR = os.environ.get("COFFRE_OPENBAO_ADDR", "")  # sinon lu dans ADDR_FICHIER
MOUNT = os.environ.get("COFFRE_MOUNT", "secret")
BASE = os.environ.get("COFFRE_BASE", "fournisseurs/instagram-meta")
# URL publique HTTPS par laquelle le NAVIGATEUR d'Ocyan atteint cette page (redirect_uri
# Meta = PUBLIC_URL + /callback). Vide tant que l'exposition HTTPS n'est pas branchee.
PUBLIC_URL = os.environ.get("COFFRE_PUBLIC_URL", "").rstrip("/")
GRAPH = os.environ.get("COFFRE_GRAPH_VER", "v21.0")
SCOPES = os.environ.get(
    "COFFRE_SCOPES",
    "instagram_basic,instagram_content_publish,pages_show_list,"
    "pages_read_engagement,business_management",
)
# Personas (#229/#179). Un chemin coffre par persona.
PERSONAS = [p for p in os.environ.get(
    "COFFRE_PERSONAS", "grace-blair,nicole-jacques,wowproductsclub").split(",") if p]

PENDING_TTL = 600  # s : duree de vie d'un state OAuth en attente
PENDING = {}       # state -> {"persona", "verifier", "ts"}
CSRF = {}          # jeton CSRF du formulaire setup -> ts

# --------------------------------------------------------------------------- journal (sans secret)
def jlog(msg):
    sys.stderr.write("[coffre-web] %s\n" % msg)
    sys.stderr.flush()

def masque(v):
    """Ne revele jamais une valeur : seulement « presente, N car. »."""
    return "presente, %d car." % len(v) if v else "(vide)"

# --------------------------------------------------------------------------- OpenBao
_token = {"val": "", "exp": 0.0}

def openbao_addr():
    if OPENBAO_ADDR:
        return OPENBAO_ADDR.rstrip("/")
    try:
        with open(ADDR_FICHIER, encoding="utf-8") as f:
            a = f.read().strip()
        if a:
            return a.rstrip("/")
    except OSError:
        pass
    return "http://100.64.0.2:8200"

def _http(method, url, data=None, headers=None, timeout=20):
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

def openbao_token():
    """Jeton depot-cles via login jwt-nomad (identite de charge Nomad). Cache court."""
    now = time.time()
    if _token["val"] and now < _token["exp"]:
        return _token["val"]
    with open(JWT_FICHIER, encoding="utf-8") as f:
        jwt = f.read().strip()
    url = "%s/v1/auth/jwt-nomad/login" % openbao_addr()
    rep = _http("POST", url, {"role": ROLE, "jwt": jwt})
    auth = rep.get("auth") or {}
    tok = auth.get("client_token", "")
    if not tok:
        raise RuntimeError("login jwt-nomad sans client_token")
    ttl = int(auth.get("lease_duration") or 600)
    _token["val"] = tok
    _token["exp"] = now + max(30, ttl - 30)
    jlog("jeton depot-cles obtenu (login jwt-nomad role=%s, ttl=%ss)" % (ROLE, ttl))
    return tok

def coffre_lire_noms(chemin):
    """NOMS des champs deja poses a BASE/chemin (jamais les valeurs). [] si absent."""
    url = "%s/v1/%s/data/%s/%s" % (openbao_addr(), MOUNT, BASE, chemin)
    try:
        rep = _http("GET", url, headers={"X-Vault-Token": openbao_token()})
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return []
        raise
    return sorted(((rep.get("data") or {}).get("data") or {}).keys())

def coffre_ecrire(chemin, champs):
    """Ecrit (create/update) BASE/chemin = champs (dict). Renvoie les noms ecrits."""
    url = "%s/v1/%s/data/%s/%s" % (openbao_addr(), MOUNT, BASE, chemin)
    _http("POST", url, {"data": champs}, headers={"X-Vault-Token": openbao_token()})
    jlog("ecrit %s/%s : %s" % (BASE, chemin, ", ".join(
        "%s=%s" % (k, masque(str(v))) for k, v in champs.items())))
    return sorted(champs.keys())

# --------------------------------------------------------------------------- PKCE / state
def pkce():
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(48)).rstrip(b"=").decode()
    chal = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, chal

def purge_pending():
    lim = time.time() - PENDING_TTL
    for k in [k for k, v in PENDING.items() if v["ts"] < lim]:
        PENDING.pop(k, None)
    for k in [k for k, t in CSRF.items() if t < lim]:
        CSRF.pop(k, None)

# --------------------------------------------------------------------------- Meta Graph
def fb_echange_code(app_id, app_secret, code, verifier, redirect_uri):
    q = urllib.parse.urlencode({
        "client_id": app_id, "client_secret": app_secret,
        "redirect_uri": redirect_uri, "code": code, "code_verifier": verifier})
    rep = _http("GET", "https://graph.facebook.com/%s/oauth/access_token?%s" % (GRAPH, q))
    return rep.get("access_token", "")

def fb_jeton_long(app_id, app_secret, court):
    q = urllib.parse.urlencode({
        "grant_type": "fb_exchange_token", "client_id": app_id,
        "client_secret": app_secret, "fb_exchange_token": court})
    rep = _http("GET", "https://graph.facebook.com/%s/oauth/access_token?%s" % (GRAPH, q))
    return rep.get("access_token", "")

def fb_page_et_ig(user_token):
    """Renvoie (page_id, page_token_long, ig_business_id) du 1er compte IG business trouve."""
    q = urllib.parse.urlencode({
        "fields": "id,access_token,instagram_business_account{id,username}",
        "access_token": user_token})
    rep = _http("GET", "https://graph.facebook.com/%s/me/accounts?%s" % (GRAPH, q))
    for page in rep.get("data") or []:
        iba = page.get("instagram_business_account") or {}
        if iba.get("id"):
            return page.get("id", ""), page.get("access_token", ""), iba.get("id", "")
    # aucun IG business rattache : on renvoie au moins la 1ere page
    pages = rep.get("data") or []
    if pages:
        return pages[0].get("id", ""), pages[0].get("access_token", ""), ""
    return "", "", ""

# --------------------------------------------------------------------------- HTML
CSS = ("body{font-family:system-ui,-apple-system,sans-serif;max-width:680px;margin:2rem auto;"
       "padding:0 1rem;color:#1b1b1f;background:#fafafa}"
       "h1{font-size:1.4rem}h2{font-size:1.1rem;margin-top:2rem}"
       ".carte{background:#fff;border:1px solid #e3e3e8;border-radius:12px;padding:1rem 1.2rem;margin:1rem 0}"
       "label{display:block;margin:.6rem 0 .2rem;font-weight:600}"
       "input[type=password],input[type=text]{width:100%;padding:.6rem;border:1px solid #c7c7cf;"
       "border-radius:8px;font-size:1rem}"
       "button,a.bouton{display:inline-block;background:#3b5bdb;color:#fff;border:0;border-radius:8px;"
       "padding:.6rem 1rem;font-size:1rem;cursor:pointer;text-decoration:none;margin-top:.6rem}"
       "a.bouton.gris{background:#868e96}"
       ".ok{color:#2b8a3e}.av{color:#b08900}.er{color:#c92a2a}"
       ".pet{color:#666;font-size:.88rem}code{background:#f1f3f5;padding:.1rem .3rem;border-radius:4px}")

def page(titre, corps):
    return ("<!doctype html><html lang=fr><head><meta charset=utf-8>"
            "<meta name=viewport content='width=device-width,initial-scale=1'>"
            "<title>%s</title><style>%s</style></head><body>%s</body></html>"
            % (html.escape(titre), CSS, corps)).encode("utf-8")

def etat_ligne(chemin, attendus):
    try:
        noms = coffre_lire_noms(chemin)
    except Exception as e:  # noqa: BLE001
        return "<span class=er>coffre injoignable (%s)</span>" % html.escape(str(e)[:80])
    manquants = [c for c in attendus if c not in noms]
    if not manquants:
        return "<span class=ok>&#10003; complet</span> <span class=pet>(%s)</span>" % ", ".join(noms)
    if noms:
        return "<span class=av>partiel</span> <span class=pet>pose: %s ; manque: %s</span>" % (
            ", ".join(noms), ", ".join(manquants))
    return "<span class=pet>pas encore pose</span>"

def html_accueil():
    csrf = secrets.token_urlsafe(24)
    CSRF[csrf] = time.time()
    app_etat = etat_ligne("app", ["app_id", "app_secret"])
    lignes = []
    for p in PERSONAS:
        e = etat_ligne(p, ["access_token", "ig_business_id", "page_id"])
        if PUBLIC_URL:
            b = "<a class=bouton href='/autoriser?persona=%s'>Autoriser %s</a>" % (
                urllib.parse.quote(p), html.escape(p))
        else:
            b = "<a class='bouton gris' title='URL publique non configuree'>Autoriser %s</a>" % html.escape(p)
        lignes.append("<div class=carte><b>%s</b> &mdash; %s<br>%s</div>" % (html.escape(p), e, b))
    exp = ("" if PUBLIC_URL else
           "<div class=carte><span class=av>Exposition HTTPS non configuree.</span> "
           "<span class=pet>Les boutons « Autoriser » s'activent quand "
           "<code>COFFRE_PUBLIC_URL</code> est renseigne et que Meta accepte "
           "<code>&lt;URL&gt;/callback</code> comme redirect URI. Voir le doc de setup.</span></div>")
    corps = (
        "<h1>Coffre &mdash; Autoriser Meta / Instagram</h1>"
        "<p class=pet>Zero copier-coller. Rien n'est affiche ni journalise : tes valeurs vont "
        "droit dans OpenBao (<code>%s/%s/*</code>).</p>"
        "%s"
        "<h2>1. App Meta (une fois)</h2>"
        "<div class=carte>App: %s"
        "<form method=post action='/setup'>"
        "<input type=hidden name=csrf value='%s'>"
        "<label>app_id</label><input type=text name=app_id autocomplete=off inputmode=numeric placeholder='(chiffres de l''App ID)'>"
        "<label>app_secret <span class=pet>(secret &mdash; jamais reaffiche)</span></label>"
        "<input type=password name=app_secret autocomplete=off placeholder='(colle ici, masque)'>"
        "<br><button type=submit>Enregistrer dans le coffre</button>"
        "<div class=pet>Entree vide = ne pas toucher le champ deja pose.</div>"
        "</form></div>"
        "<h2>2. Par persona (clic)</h2>%s"
        % (html.escape(MOUNT), html.escape(BASE), exp, app_etat, csrf, "".join(lignes)))
    return page("Coffre Meta/Instagram", corps)

# --------------------------------------------------------------------------- handler
class H(BaseHTTPRequestHandler):
    server_version = "coffre-web"

    def log_message(self, fmt, *args):  # jamais d'URL/secret dans le log d'acces
        jlog("%s %s" % (self.command, self.path.split("?", 1)[0]))

    def _envoyer(self, code, corps, ctype="text/html; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corps)

    def do_GET(self):
        purge_pending()
        ruta = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(ruta.query)
        if ruta.path == "/healthz":
            return self._envoyer(200, b"ok\n", "text/plain")
        if ruta.path == "/":
            return self._envoyer(200, html_accueil())
        if ruta.path == "/autoriser":
            return self._autoriser(q)
        if ruta.path == "/callback":
            return self._callback(q)
        return self._envoyer(404, page("404", "<p>Introuvable. <a href='/'>Accueil</a></p>"))

    def do_POST(self):
        if urllib.parse.urlparse(self.path).path != "/setup":
            return self._envoyer(404, page("404", "<p>Introuvable.</p>"))
        n = int(self.headers.get("Content-Length") or 0)
        form = urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8"))
        csrf = (form.get("csrf") or [""])[0]
        if csrf not in CSRF:
            return self._envoyer(400, page("Erreur", "<p class=er>Jeton de formulaire invalide ou expire. "
                                           "<a href='/'>Recommencer</a></p>"))
        CSRF.pop(csrf, None)
        champs = {}
        for k in ("app_id", "app_secret"):
            v = (form.get(k) or [""])[0].strip()
            if v:
                champs[k] = v
        if not champs:
            return self._envoyer(200, page("Rien a faire",
                                  "<p>Aucun champ rempli (rien touche). <a href='/'>Retour</a></p>"))
        try:
            ecrits = coffre_ecrire("app", champs)
        except Exception as e:  # noqa: BLE001
            jlog("echec ecriture app : %s" % e)
            return self._envoyer(502, page("Erreur coffre",
                                  "<p class=er>Echec d'ecriture (%s). Rien perdu. <a href='/'>Retour</a></p>"
                                  % html.escape(str(e)[:120])))
        return self._envoyer(200, page("Enregistre",
                              "<p class=ok>&#10003; App Meta enregistree : %s.</p>"
                              "<p class=pet>Les valeurs ne sont ni affichees ni journalisees.</p>"
                              "<p><a href='/'>Retour</a></p>" % ", ".join(ecrits)))

    def _autoriser(self, q):
        if not PUBLIC_URL:
            return self._envoyer(409, page("Exposition manquante",
                                  "<p class=av>URL publique non configuree (<code>COFFRE_PUBLIC_URL</code>). "
                                  "Impossible de lancer OAuth. <a href='/'>Retour</a></p>"))
        persona = (q.get("persona") or [""])[0]
        if persona not in PERSONAS:
            return self._envoyer(400, page("Erreur", "<p class=er>Persona inconnu. <a href='/'>Retour</a></p>"))
        try:
            noms = coffre_lire_noms("app")
        except Exception as e:  # noqa: BLE001
            return self._envoyer(502, page("Erreur coffre", "<p class=er>Coffre injoignable (%s). "
                                  "<a href='/'>Retour</a></p>" % html.escape(str(e)[:100])))
        if "app_id" not in noms or "app_secret" not in noms:
            return self._envoyer(409, page("App manquante",
                                  "<p class=av>Renseigne d'abord app_id + app_secret (etape 1). "
                                  "<a href='/'>Retour</a></p>"))
        app_id = self._app_id()
        verifier, chal = pkce()
        state = secrets.token_urlsafe(24)
        PENDING[state] = {"persona": persona, "verifier": verifier, "ts": time.time()}
        params = urllib.parse.urlencode({
            "client_id": app_id, "redirect_uri": PUBLIC_URL + "/callback",
            "state": state, "response_type": "code", "scope": SCOPES,
            "code_challenge": chal, "code_challenge_method": "S256"})
        url = "https://www.facebook.com/%s/dialog/oauth?%s" % (GRAPH, params)
        return self._envoyer(302, b"", extra={"Location": url})

    def _callback(self, q):
        state = (q.get("state") or [""])[0]
        pend = PENDING.pop(state, None)
        if not pend:
            return self._envoyer(400, page("Erreur", "<p class=er>State invalide ou expire (anti-CSRF). "
                                  "<a href='/'>Recommencer</a></p>"))
        if q.get("error"):
            return self._envoyer(200, page("Refuse",
                                  "<p class=av>Autorisation refusee cote Meta : %s. <a href='/'>Retour</a></p>"
                                  % html.escape((q.get("error_description") or q.get("error") or [""])[0])))
        code = (q.get("code") or [""])[0]
        if not code:
            return self._envoyer(400, page("Erreur", "<p class=er>Pas de code. <a href='/'>Retour</a></p>"))
        persona = pend["persona"]
        try:
            app_id, app_secret = self._app_creds()
            court = fb_echange_code(app_id, app_secret, code, pend["verifier"], PUBLIC_URL + "/callback")
            if not court:
                raise RuntimeError("echange code->jeton vide")
            longv = fb_jeton_long(app_id, app_secret, court) or court
            page_id, page_token, ig = fb_page_et_ig(longv)
            access = page_token or longv
            champs = {"access_token": access, "ig_business_id": ig, "page_id": page_id}
            ecrits = coffre_ecrire(persona, champs)
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:200] if hasattr(e, "read") else str(e)
            jlog("callback %s : HTTP %s" % (persona, e.code))
            return self._envoyer(502, page("Erreur Meta/coffre",
                                  "<p class=er>Echec (%s). <a href='/'>Retour</a></p>" % html.escape(detail)))
        except Exception as e:  # noqa: BLE001
            jlog("callback %s : %s" % (persona, e))
            return self._envoyer(502, page("Erreur",
                                  "<p class=er>Echec (%s). <a href='/'>Retour</a></p>" % html.escape(str(e)[:150])))
        return self._envoyer(200, page("Autorise",
                              "<p class=ok>&#10003; %s autorise.</p><ul>"
                              "<li>access_token : %s</li><li>ig_business_id : %s</li>"
                              "<li>page_id : %s</li></ul>"
                              "<p class=pet>access_token jamais affiche ni journalise. "
                              "Ecrit: %s.</p><p><a href='/'>Retour</a></p>"
                              % (html.escape(persona), masque(access),
                                 html.escape(ig or "(aucun)"), html.escape(page_id or "(aucun)"),
                                 ", ".join(ecrits))))

    # -- creds app (non exposes dans le HTML)
    def _app_id(self):
        return self._app_creds()[0]

    def _app_creds(self):
        url = "%s/v1/%s/data/%s/app" % (openbao_addr(), MOUNT, BASE)
        rep = _http("GET", url, headers={"X-Vault-Token": openbao_token()})
        d = (rep.get("data") or {}).get("data") or {}
        return d.get("app_id", ""), d.get("app_secret", "")

# --------------------------------------------------------------------------- selftest
def selftest():
    ok = True
    v, c = pkce()
    recompute = base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()
    assert c == recompute, "PKCE challenge != sha256(verifier)"
    print("PKCE: challenge = S256(verifier) OK")
    # etat PENDING + purge
    PENDING["s1"] = {"persona": "grace-blair", "verifier": v, "ts": time.time() - PENDING_TTL - 1}
    PENDING["s2"] = {"persona": "nicole-jacques", "verifier": v, "ts": time.time()}
    purge_pending()
    assert "s1" not in PENDING and "s2" in PENDING, "purge PENDING KO"
    print("purge state expire OK")
    # masque ne revele rien
    assert masque("abcdef") == "presente, 6 car." and masque("") == "(vide)"
    print("masque (noms/longueurs, jamais la valeur) OK")
    # ecriture coffre : payload + appel, avec _http monkeypatche (aucun reseau)
    global _http, _token
    vus = {}
    _token = {"val": "T", "exp": time.time() + 999}
    def faux_http(method, url, data=None, headers=None, timeout=20):
        vus["method"], vus["url"], vus["data"] = method, url, data
        vus["token"] = (headers or {}).get("X-Vault-Token")
        return {}
    _http = faux_http
    noms = coffre_ecrire("grace-blair", {"access_token": "xxxxx", "ig_business_id": "17", "page_id": "99"})
    assert vus["method"] == "POST", vus
    assert vus["url"].endswith("/v1/secret/data/fournisseurs/instagram-meta/grace-blair"), vus["url"]
    assert vus["data"] == {"data": {"access_token": "xxxxx", "ig_business_id": "17", "page_id": "99"}}
    assert vus["token"] == "T"
    assert noms == ["access_token", "ig_business_id", "page_id"]
    print("coffre_ecrire: POST KV v2 sur le bon chemin, token depot-cles, payload correct OK")
    # URL d'autorisation bien formee (sans reseau)
    params = urllib.parse.urlencode({"client_id": "123", "redirect_uri": "https://x/callback",
                                     "state": "s", "response_type": "code", "scope": SCOPES,
                                     "code_challenge": c, "code_challenge_method": "S256"})
    u = "https://www.facebook.com/%s/dialog/oauth?%s" % (GRAPH, params)
    assert "instagram_content_publish" in u and "code_challenge_method=S256" in u
    print("URL OAuth: scopes + PKCE S256 presents OK")
    print("SELFTEST OK" if ok else "SELFTEST KO")

def main():
    if "--selftest" in sys.argv:
        return selftest()
    jlog("demarrage sur %s:%s  openbao=%s  base=%s/%s  public=%s  personas=%s"
         % (BIND, PORT, openbao_addr(), MOUNT, BASE, PUBLIC_URL or "(non configuree)", ",".join(PERSONAS)))
    ThreadingHTTPServer((BIND, PORT), H).serve_forever()

if __name__ == "__main__":
    main()
COFFREPY
      }

      resources {
        cpu        = 100
        memory     = 128
        memory_max = 256
      }

      logs {
        max_files     = 2
        max_file_size = 5
      }
    }
  }
}
