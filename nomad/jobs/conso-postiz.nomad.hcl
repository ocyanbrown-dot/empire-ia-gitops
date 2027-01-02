# Consommateur ARGENT #175 Postiz (tranché par Ocyan, docs/DECISIONS.md [D-26] ; planificateur de publications réseaux
# sociaux, fourche SamurAIGPT/postiz-cheap servie sur le VPS « vole »). Ce job NE relance PAS Postiz : il le CONSOMME en
# client. Il lit l'URL et la clé d'API du coffre au RUNTIME (secret/data/fournisseurs/postiz -> url, api_key), initialise
# un client Postiz (stdlib seule), et expose l'état du câblage. Aucun secret dans l'image ni dans le job : l'app
# s'authentifie à OpenBao avec l'identité de charge Nomad (JWT signé par Nomad, méthode jwt-nomad, rôle conso-postiz,
# policy « lire secret/data/fournisseurs/postiz »), EXACTEMENT comme coffre-web (#229/#179) et bao agent + depot-cles.
#
# Le rôle jwt-nomad « conso-postiz » est déclaré dans nomad/jobs/openbao.nomad.hcl (bloc initialize, ne rejoue qu'au
# bootstrap d'un stockage vide) : sur le vault VIVANT, l'appliquer UNE fois via nomad/brouillons/
# openbao-administration-175-postiz.nomad.hcl (même patron que coffre-web). Tant que le rôle n'existe pas, le service
# SERT quand même : /etat rend coffre_ok=0 et rien n'est perdu (échec propre).
#
# EN SERVICE PLEIN = un vrai post planifié/publié : il exige les clés d'un compte d'Ocyan au coffre (le « tap » d'Ocyan ;
# limite « connexion » de [D-37]). Sans clés : le câblage est prouvé (service vivant + lecture coffre + client initialisé),
# la preuve de travail reste ILLISIBLE (jamais fausse-verte) et le module plafonne honnêtement à RÉPOND (4). Dès que les
# clés sont déposées, la sonde de travail devient lisible et le module monte seul (4.5 -> 5).
#
# Réseau hôte lié au maillage (docs/erreurs_connues/nomad.md R4 : le pont Docker ne joint pas 100.64.0.x) : l'app joint
# OpenBao (tour) et Postiz (VPS) par le maillage, et s'inscrit au service Nomad « conso-postiz » sur ${meta.maillage_ip}.
# stdlib Python seule (aucune dépendance pip) ; image python:slim déjà figée et présente sur la tour (rsshub-flux / coffre-web).
locals {
  # renovate: datasource=docker depName=python
  # même empreinte que coffre-web / rsshub-flux (image officielle python:3.12-slim figée) : déjà présente sur la tour.
  python_image = "3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
}

job "conso-postiz" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 30

  group "conso" {
    count = 1

    # [F-18] plafond du VPS 55 % : le consommateur n'y va pas ; Nomad le place (spread) sur la tour ou un portable,
    # contrainte : d'où il joint OpenBao (100.64.0.2:8200) et Postiz (VPS) par le maillage — node.class != "leger".
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    service {
      name     = "conso-postiz"
      provider = "nomad"
      port     = "8175"
      address  = "${meta.maillage_ip}"
      tags     = ["argent", "postiz", "consommateur", "publication-sociale"]

      # /healthz : 200 dès que le serveur répond. Ce n'est PAS la preuve métier (SLO) : il sert seulement à Nomad pour
      # relancer un serveur mort. La preuve RÉPOND/TRAVAIL est lue hors de Nomad (canari -> textfile -> Prometheus).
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

    task "conso" {
      driver       = "docker"
      kill_timeout = "15s"

      # Identité de charge Nomad présentée à OpenBao (audience « openbao », celle de la méthode jwt-nomad). Le fichier
      # /secrets/nomad_openbao.jwt est lu par l'app pour auth/jwt-nomad/login (rôle conso-postiz, policy conso-postiz).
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
        args         = ["-u", "/local/conso_postiz.py"]
      }

      env {
        CP_BIND         = "${meta.maillage_ip}"
        CP_PORT         = "8175"
        CP_ROLE         = "conso-postiz"
        CP_JWT          = "/secrets/nomad_openbao.jwt"
        CP_ADDR_FICHIER = "/local/addr"
        CP_MOUNT        = "secret"
        CP_SECRET       = "fournisseurs/postiz"
        # Endpoint Postiz exercé pour prouver la capacité de publication (lecture authentifiée de l'API des posts).
        # Fourche postiz-cheap : à confirmer en direct quand les clés existent (voir changements.d/argent-175-postiz.md).
        CP_CANARI_PATH  = "/public/v1/posts"
      }

      # Adresse d'OpenBao par le maillage (découverte Nomad, liaison any-to-any #1027), jamais en dur.
      template {
        destination = "local/addr"
        change_mode = "restart"
        data        = <<-EOT
        {{ range nomadService "openbao" }}http://{{ .Address }}:{{ .Port }}{{ end }}
        EOT
      }

      # L'app (stdlib seule). Délimiteurs [[[ ]]] : le code n'en contient aucun, donc il est copié verbatim (aucun rendu).
      template {
        destination     = "local/conso_postiz.py"
        change_mode     = "restart"
        left_delimiter  = "[[["
        right_delimiter = "]]]"
        data            = <<CONSOPY
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Consommateur ARGENT #175 Postiz : client qui lit ses cles du coffre OpenBao au runtime et exerce l'API Postiz.

But metier : planifier / publier un post sur les reseaux sociaux via Postiz (serveur self-host du VPS), sans qu'aucun
secret ne soit pose a la main ni ne transite par le chat ou un journal.

Auth coffre : identite de charge Nomad (JWT) -> auth/jwt-nomad/login role conso-postiz (policy « lire
secret/data/fournisseurs/postiz »), MEME methode que coffre_assistant.sh / coffre-web, ici par l'API HTTP d'OpenBao.
AUCUN secret OpenBao dans l'image ni dans le job.

stdlib seulement. Aucune valeur de secret n'est jamais ecrite dans un log : on ne journalise que des NOMS de champs et
des LONGUEURS. Le service SERT meme quand le role n'est pas encore applique ou les cles absentes (echec propre, rien
perdu) : /etat rend alors coffre_ok=0 ou cles_presentes=0.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# --------------------------------------------------------------------------- config
BIND = os.environ.get("CP_BIND", "127.0.0.1")
PORT = int(os.environ.get("CP_PORT", "8175"))
ROLE = os.environ.get("CP_ROLE", "conso-postiz")
JWT_FICHIER = os.environ.get("CP_JWT", "/secrets/nomad_openbao.jwt")
ADDR_FICHIER = os.environ.get("CP_ADDR_FICHIER", "/local/addr")
OPENBAO_ADDR = os.environ.get("CP_OPENBAO_ADDR", "")  # sinon lu dans ADDR_FICHIER
MOUNT = os.environ.get("CP_MOUNT", "secret")
SECRET = os.environ.get("CP_SECRET", "fournisseurs/postiz")
CANARI_PATH = os.environ.get("CP_CANARI_PATH", "/public/v1/posts")
DELAI = int(os.environ.get("CP_DELAI", "15"))

# --------------------------------------------------------------------------- journal (sans secret)
def jlog(msg):
    print("[conso-postiz] " + msg, file=sys.stderr)
    sys.stderr.flush()

def masque(v):
    """Ne revele jamais une valeur : seulement « presente, N car. »."""
    return "presente, %d car." % len(v) if v else "(vide)"

# --------------------------------------------------------------------------- HTTP util
def _http(method, url, data=None, headers=None, timeout=None):
    hdr = {"Accept": "application/json"}
    if headers:
        hdr.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        hdr["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=hdr, method=method)
    with urllib.request.urlopen(req, timeout=timeout or DELAI) as r:
        raw = r.read().decode("utf-8", "replace")
        code = r.getcode()
    return code, (json.loads(raw) if raw.strip().startswith(("{", "[")) else {"_texte": raw[:200]})

# --------------------------------------------------------------------------- OpenBao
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

_token = {"val": "", "exp": 0.0}

def openbao_token():
    """Jeton conso-postiz via login jwt-nomad (identite de charge Nomad). Cache court. Leve si le role n'existe pas."""
    now = time.time()
    if _token["val"] and now < _token["exp"]:
        return _token["val"]
    with open(JWT_FICHIER, encoding="utf-8") as f:
        jwt = f.read().strip()
    _, rep = _http("POST", "%s/v1/auth/jwt-nomad/login" % openbao_addr(), {"role": ROLE, "jwt": jwt})
    auth = rep.get("auth") or {}
    tok = auth.get("client_token", "")
    if not tok:
        raise RuntimeError("login jwt-nomad sans client_token (role %s applique ?)" % ROLE)
    ttl = int(auth.get("lease_duration") or 600)
    _token["val"] = tok
    _token["exp"] = now + max(30, ttl - 30)
    jlog("jeton conso-postiz obtenu (login jwt-nomad role=%s, ttl=%ss)" % (ROLE, ttl))
    return tok

def lire_cles():
    """Lit secret/data/fournisseurs/postiz -> (url, api_key). ('', '') si le chemin n'est pas encore pose (404)."""
    url = "%s/v1/%s/data/%s" % (openbao_addr(), MOUNT, SECRET)
    try:
        _, rep = _http("GET", url, headers={"X-Vault-Token": openbao_token()})
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return "", ""
        raise
    d = ((rep.get("data") or {}).get("data") or {})
    return str(d.get("url", "")).rstrip("/"), str(d.get("api_key", ""))

# --------------------------------------------------------------------------- client Postiz
def postiz_capacite(url, api_key, chemin=None):
    """Exerce l'API Postiz avec la cle (lecture authentifiee de l'API des posts) : prouve que le client peut
    planifier/publier. Renvoie (ok, code, detail_sans_secret). N'ecrit JAMAIS la cle."""
    chemin = chemin or CANARI_PATH
    plein = url + chemin
    try:
        code, rep = _http("GET", plein, headers={"Authorization": api_key})
    except urllib.error.HTTPError as e:
        return False, getattr(e, "code", 0), "HTTP %s" % getattr(e, "code", "?")
    except Exception as e:  # noqa: BLE001
        return False, 0, "%s: %s" % (type(e).__name__, str(e)[:80])
    ok = 200 <= code < 300
    return ok, code, ("%d objets" % len(rep)) if isinstance(rep, list) else ("code %d" % code)

def etat():
    """Etat du cablage, sans jamais reveler une valeur de secret. publication_ok n'est present QUE si les cles sont la
    (sinon la preuve de travail reste ILLISIBLE, jamais fausse-verte)."""
    e = {"coffre_ok": 0, "cles_presentes": 0, "postiz_joignable": 0, "client_init": 0}
    try:
        url, api_key = lire_cles()
        e["coffre_ok"] = 1
    except Exception as exc:  # noqa: BLE001
        e["erreur"] = "coffre: %s" % str(exc)[:120]
        return e
    e["url"] = masque(url)
    e["api_key"] = masque(api_key)
    if not (url and api_key):
        e["note"] = "cles absentes : EN SERVICE plein exige le depot des cles par Ocyan (secret/data/fournisseurs/postiz)"
        return e
    e["cles_presentes"] = 1
    e["client_init"] = 1  # url + cle presentes : le client Postiz est initialise
    ok, code, detail = postiz_capacite(url, api_key)
    e["postiz_joignable"] = 1 if code else 0
    e["publication_ok"] = 1 if ok else 0
    e["postiz_detail"] = detail
    return e

# --------------------------------------------------------------------------- handler
class H(BaseHTTPRequestHandler):
    server_version = "conso-postiz"

    def log_message(self, fmt, *args):  # jamais d'URL/secret dans le log d'acces
        jlog("%s %s" % (self.command, self.path.split("?", 1)[0]))

    def _envoyer(self, code, corps, ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(corps)

    def do_GET(self):
        ruta = self.path.split("?", 1)[0]
        if ruta == "/healthz":
            return self._envoyer(200, b"ok", "text/plain")
        if ruta in ("/etat", "/canari"):
            e = etat()
            return self._envoyer(200, json.dumps(e, ensure_ascii=False).encode("utf-8"))
        return self._envoyer(404, b'{"erreur":"introuvable"}')

# --------------------------------------------------------------------------- selftest (hors ligne, aucun reseau)
def selftest():
    global _http, _token
    assert masque("abcdef") == "presente, 6 car." and masque("") == "(vide)"
    print("masque (noms/longueurs, jamais la valeur) OK")
    vus = {}
    _token = {"val": "T", "exp": time.time() + 999}

    # 1) cles absentes (404 du coffre) : cles_presentes=0, publication_ok ABSENT (preuve travail illisible, jamais verte)
    def http_404(method, url, data=None, headers=None, timeout=None):
        if url.endswith("/v1/auth/jwt-nomad/login"):
            return 200, {"auth": {"client_token": "T", "lease_duration": 600}}
        raise urllib.error.HTTPError(url, 404, "not found", {}, None)
    _http = http_404
    e = etat()
    assert e["coffre_ok"] == 1 and e["cles_presentes"] == 0, e
    assert "publication_ok" not in e, "publication_ok ne doit PAS exister sans cles (illisible, pas faux-vert)"
    print("gated (cles absentes) : coffre_ok=1, cles_presentes=0, publication_ok absent OK")

    # 2) cles presentes + Postiz rend 200 : publication_ok=1, et la cle n'apparait jamais en clair dans l'etat
    def http_ok(method, url, data=None, headers=None, timeout=None):
        if url.endswith("/v1/auth/jwt-nomad/login"):
            return 200, {"auth": {"client_token": "T", "lease_duration": 600}}
        if "/data/fournisseurs/postiz" in url:
            vus["vault_token"] = (headers or {}).get("X-Vault-Token")
            return 200, {"data": {"data": {"url": "http://100.64.0.1:3000", "api_key": "SECRET-xyz-123"}}}
        vus["postiz_url"] = url
        vus["auth"] = (headers or {}).get("Authorization")
        return 200, [{"id": "p1"}, {"id": "p2"}]
    _http = http_ok
    e = etat()
    assert e["cles_presentes"] == 1 and e["client_init"] == 1 and e["publication_ok"] == 1, e
    assert vus["vault_token"] == "T"
    assert vus["postiz_url"] == "http://100.64.0.1:3000" + CANARI_PATH, vus["postiz_url"]
    assert vus["auth"] == "SECRET-xyz-123"
    assert "SECRET-xyz-123" not in json.dumps(e), "la cle ne doit jamais apparaitre en clair dans l'etat"
    assert e["api_key"] == "presente, 14 car."
    print("cles presentes + Postiz 200 : publication_ok=1, cle jamais en clair OK")

    # 3) cles presentes mais Postiz refuse (401) : publication_ok=0 (vrai echec mesurable)
    def http_401(method, url, data=None, headers=None, timeout=None):
        if url.endswith("/v1/auth/jwt-nomad/login"):
            return 200, {"auth": {"client_token": "T", "lease_duration": 600}}
        if "/data/fournisseurs/postiz" in url:
            return 200, {"data": {"data": {"url": "http://x", "api_key": "k"}}}
        raise urllib.error.HTTPError(url, 401, "unauthorized", {}, None)
    _http = http_401
    e = etat()
    assert e["cles_presentes"] == 1 and e["publication_ok"] == 0, e
    print("cles presentes + Postiz 401 : publication_ok=0 (echec reel mesure) OK")
    print("SELFTEST OK")

def main():
    if "--selftest" in sys.argv:
        return selftest()
    jlog("demarrage sur %s:%s  openbao=%s  secret=%s/%s  canari_path=%s"
         % (BIND, PORT, openbao_addr(), MOUNT, SECRET, CANARI_PATH))
    ThreadingHTTPServer((BIND, PORT), H).serve_forever()

if __name__ == "__main__":
    main()
CONSOPY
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
