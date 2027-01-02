# Amazon Associates (#349, ARGENT) : générateur/valideur de liens d'affiliation taggés. Chaque heure, de bout en bout,
# le job lit l'identifiant de suivi (tracking_id) dans OpenBao AU RUNTIME (rôle de lecture amazon-associates lié à ce
# job_id, policy amazon-associates-lecture : read secret/data/fournisseurs/amazon-associates), fabrique un lien
# d'affiliation taggé pour un ASIN canari, puis VÉRIFIE le lien : schéma https, domaine Amazon (jamais un raccourcisseur
# — Amazon ne paie pas la commission après une redirection, registre #349), et le paramètre tag == le tracking_id lu.
# C'est la fonction ARGENT prouvable sans identifiants complets : produire un lien qui attribue la commission.
#
# Auth coffre : RÉPLIQUE le patron depot-cles/coffre-web (identité de charge Nomad, aud=openbao -> auth/jwt-nomad/login
# rôle amazon-associates ; ici par l'API HTTP d'OpenBao, stdlib seule). AUCUN secret OpenBao dans l'image ni le job ;
# aucune valeur n'est journalisée (seulement des noms de champs et des longueurs). Le tracking_id n'existe pas tant
# qu'Ocyan ne l'a pas déposé au coffre, et le rôle amazon-associates doit être appliqué une fois sur le vault vivant
# (nomad/brouillons/openbao-administration-amazon-associates.nomad.hcl) : tant que l'un manque, le job ÉCHOUE proprement
# (rouge honnête, rien perdu) et le module reste sous EN SERVICE ; dès que les deux sont là, il monte seul (~1 h).
#
# Mesure : nomad_nomad_job_summary_complete et _failed avec parent_id="amazon-associates" (publiées par le chef de Nomad,
# lues par le Prometheus de la tour = vérificateur indépendant, jamais le job lui-même). SLO : slo/amazon-associates.yaml.
# Extension GATED (non bâtie ici) : lecture quotidienne du rapport de ventes Associates Central par Playwright (exige la
# connexion une fois d'Ocyan + assoc_email/assoc_password), et l'API Product Advertising (approbation Amazon après
# ventes) ; voir docs/AMAZON_ASSOCIATES.md. Pannes connues : docs/erreurs_connues/amazon-associates.md.
#
# stdlib Python seule (aucune dépendance pip) ; image python:slim déjà figée et présente sur la tour (coffre-web, rsshub).
locals {
  # renovate: datasource=docker depName=python
  # même empreinte que coffre-web / rsshub-flux (image officielle python:3.12-slim figée) : déjà présente sur la tour.
  python_image = "3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
}

job "amazon-associates" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  periodic {
    crons            = ["17 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "lien" {
    # contrainte : plafond du VPS (55 %, [F-18]) ; le canari de lien va sur la tour ou un portable, jamais sur « leger »
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    # contrainte : matériel : Docker installé et sain sur la machine (image officielle python:slim)
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    restart {
      attempts = 0
      mode     = "fail"
    }

    # L'exécution suivante arrive dans une heure : un échec reste un échec, visible dans la mesure.
    reschedule {
      attempts  = 0
      unlimited = false
    }

    ephemeral_disk {
      size = 10
    }

    task "lien" {
      driver = "docker"

      # Identité de charge Nomad présentée à OpenBao (même aud « openbao » que depot-cles/coffre-web) : le fichier
      # /secrets/nomad_openbao.jwt est lu par l'app pour auth/jwt-nomad/login (rôle amazon-associates, policy lecture).
      identity {
        name = "openbao"
        aud  = ["openbao"]
        file = true
        ttl  = "1h"
      }

      config {
        image        = "python:${local.python_image}"
        # Réseau de l'hôte : OpenBao écoute sur l'adresse du maillage de la tour (docs/erreurs_connues/nomad.md R4 : le
        # pont Docker ne joint pas 100.64.0.2).
        network_mode = "host"
        command      = "python3"
        args         = ["-u", "/local/amazon_associates.py"]
      }

      env {
        AA_ROLE         = "amazon-associates"
        AA_JWT          = "/secrets/nomad_openbao.jwt"
        AA_ADDR_FICHIER = "/local/addr"
        AA_MOUNT        = "secret"
        AA_BASE         = "fournisseurs/amazon-associates"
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
        destination     = "local/amazon_associates.py"
        change_mode     = "restart"
        left_delimiter  = "[[["
        right_delimiter = "]]]"
        data            = <<AAPY
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Amazon Associates (#349) : génère et VÉRIFIE un lien d'affiliation taggé.

But ARGENT : produire un lien qui attribue la commission = un lien DIRECT vers un
produit Amazon portant le parametre tag == l'identifiant de suivi (tracking_id), sans
aucun raccourcisseur (Amazon ne paie pas apres une redirection, registre #349).

Le tracking_id est lu AU RUNTIME dans OpenBao (secret/data/<base>), jamais en dur :
identite de charge Nomad (JWT, aud=openbao) -> auth/jwt-nomad/login role amazon-associates
(meme patron que coffre_assistant.sh / coffre-web, par l'API HTTP). AUCUN secret dans
l'image ni le job ; aucune valeur n'est journalisee (NOMS de champs et LONGUEURS seulement).

--selftest : joue la logique pure (taggage, validation, idempotence, refus des
raccourcisseurs) avec un tag bidon, SANS reseau ni OpenBao (teste par tests/test_amazon_associates.py).
"""
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

ROLE = os.environ.get("AA_ROLE", "amazon-associates")
JWT_FICHIER = os.environ.get("AA_JWT", "/secrets/nomad_openbao.jwt")
ADDR_FICHIER = os.environ.get("AA_ADDR_FICHIER", "/local/addr")
OPENBAO_ADDR = os.environ.get("AA_OPENBAO_ADDR", "")
MOUNT = os.environ.get("AA_MOUNT", "secret")
BASE = os.environ.get("AA_BASE", "fournisseurs/amazon-associates")

# ASIN canari SYNTHETIQUE (format valide, aucun produit reel visé) : seul le tag prouve l'attribution.
ASIN_CANARI = os.environ.get("AA_ASIN", "B0CANARI01")
MARCHE_DEFAUT = os.environ.get("AA_MARCHE", "www.amazon.com")

# Domaines Amazon reconnus (marche direct, JAMAIS un raccourcisseur).
RE_AMAZON = re.compile(
    r"^(?:www\.)?amazon\.(?:com|ca|co\.uk|co\.jp|com\.mx|com\.br|com\.au|de|fr|es|it|nl|se|pl|sg|ae|sa|in)$")
# Raccourcisseurs / redirecteurs a refuser (Amazon ne paie pas la commission apres une redirection).
RACCOURCISSEURS = {"amzn.to", "amzn.com", "a.co", "amzn.eu", "amzn.asia",
                   "bit.ly", "tinyurl.com", "t.co", "ow.ly", "buff.ly", "rebrand.ly"}
# Un identifiant de suivi Amazon finit par le suffixe du marche « -NN » (ex. -20 = .com, -21 = .co.uk).
RE_TRACKING = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,48}-\d{2}$")


def jlog(msg):
    sys.stderr.write("[amazon-associates] %s\n" % msg)
    sys.stderr.flush()


def masque(v):
    return "present, %d car." % len(v) if v else "(vide)"


# --------------------------------------------------------------------- logique pure (testee)
def valider_tracking_id(tid):
    if not tid or not isinstance(tid, str):
        raise ValueError("tracking_id absent")
    if not RE_TRACKING.match(tid):
        raise ValueError("tracking_id mal forme (attendu « nom-NN », suffixe du marche)")
    return tid


def lien_tagge(cible, tracking_id, marche=MARCHE_DEFAUT):
    """Renvoie un lien d'affiliation DIRECT et taggé.

    cible : un ASIN (10 car.) ou une URL produit Amazon. Le tag est pose/remplace (idempotent).
    Refuse tout raccourcisseur : l'attribution se perd apres une redirection.
    """
    valider_tracking_id(tracking_id)
    if re.fullmatch(r"[A-Za-z0-9]{10}", cible or ""):
        u = urllib.parse.urlsplit("https://%s/dp/%s" % (marche, cible))
    else:
        u = urllib.parse.urlsplit(cible)
        if u.scheme not in ("http", "https") or not u.netloc:
            raise ValueError("cible n'est ni un ASIN ni une URL http(s)")
    hote = u.netloc.lower().split("@")[-1].split(":")[0]
    if hote in RACCOURCISSEURS or not RE_AMAZON.match(hote):
        raise ValueError("domaine « %s » : pas un marche Amazon direct (raccourcisseur refuse)" % hote)
    # tag pose/remplace, les autres parametres gardes
    params = [(k, v) for k, v in urllib.parse.parse_qsl(u.query, keep_blank_values=True) if k != "tag"]
    params.append(("tag", tracking_id))
    return urllib.parse.urlunsplit(("https", u.netloc, u.path, urllib.parse.urlencode(params), ""))


def valider_lien(lien, tracking_id):
    """Vrai si le lien attribue bien la commission : https + marche Amazon direct + tag == tracking_id."""
    u = urllib.parse.urlsplit(lien)
    if u.scheme != "https":
        raise ValueError("lien non https")
    hote = u.netloc.lower().split(":")[0]
    if hote in RACCOURCISSEURS or not RE_AMAZON.match(hote):
        raise ValueError("lien hors marche Amazon direct (%s)" % hote)
    q = dict(urllib.parse.parse_qsl(u.query, keep_blank_values=True))
    if q.get("tag") != tracking_id:
        raise ValueError("tag du lien != tracking_id")
    if not re.search(r"/(?:dp|gp/product|gp/aw/d)/[A-Za-z0-9]{10}", u.path):
        raise ValueError("lien sans ASIN produit reconnaissable")
    return True


# --------------------------------------------------------------------- OpenBao (HTTP, stdlib)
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


def openbao_token():
    with open(JWT_FICHIER, encoding="utf-8") as f:
        jwt = f.read().strip()
    rep = _http("POST", "%s/v1/auth/jwt-nomad/login" % openbao_addr(), {"role": ROLE, "jwt": jwt})
    tok = (rep.get("auth") or {}).get("client_token", "")
    if not tok:
        raise RuntimeError("login jwt-nomad sans client_token (role %s applique ?)" % ROLE)
    return tok


def lire_fournisseur():
    url = "%s/v1/%s/data/%s" % (openbao_addr(), MOUNT, BASE)
    rep = _http("GET", url, headers={"X-Vault-Token": openbao_token()})
    return (rep.get("data") or {}).get("data") or {}


# --------------------------------------------------------------------- selftest (sans reseau)
def selftest():
    tag = "exempletest-20"
    lien = lien_tagge(ASIN_CANARI, tag)
    assert valider_lien(lien, tag), lien
    assert lien.startswith("https://www.amazon.com/dp/%s?" % ASIN_CANARI), lien
    assert lien.endswith("tag=exempletest-20"), lien
    print("taggage ASIN -> lien direct + tag OK")
    # idempotence : re-taggage remplace, ne duplique pas
    deux = lien_tagge(lien, "autre-21")
    assert deux.count("tag=") == 1 and deux.endswith("tag=autre-21"), deux
    print("idempotence (tag remplace, jamais duplique) OK")
    # URL produit deja formee, autres parametres gardes
    u = lien_tagge("https://www.amazon.ca/dp/B0CANARI01?th=1", "nic-20")
    assert "th=1" in u and u.endswith("tag=nic-20") and "amazon.ca" in u, u
    print("URL produit : parametres gardes, tag ajoute OK")
    # refus des raccourcisseurs / redirections
    for mauvais in ("https://amzn.to/abc123", "https://a.co/d/abcd", "https://bit.ly/xyz"):
        try:
            lien_tagge(mauvais, tag)
            raise AssertionError("raccourcisseur accepte: %s" % mauvais)
        except ValueError:
            pass
    print("refus des raccourcisseurs (attribution perdue apres redirection) OK")
    # tracking_id mal forme refuse
    for mauvais in ("", "sans-suffixe", "a b-20", "x" * 80 + "-20"):
        try:
            valider_tracking_id(mauvais)
            raise AssertionError("tracking_id invalide accepte: %r" % mauvais)
        except ValueError:
            pass
    print("tracking_id mal forme refuse OK")
    # un lien au mauvais tag est rejete par valider_lien
    try:
        valider_lien(lien, "autre-20")
        raise AssertionError("tag errone accepte")
    except ValueError:
        pass
    print("valider_lien rejette un tag qui ne correspond pas OK")
    print("SELFTEST OK")
    return 0


def main():
    if "--selftest" in sys.argv:
        return selftest()
    champs = lire_fournisseur()
    tid = champs.get("tracking_id", "")
    marche = champs.get("marketplace") or MARCHE_DEFAUT
    jlog("tracking_id %s ; marche %s" % (masque(tid), marche))
    lien = lien_tagge(ASIN_CANARI, tid, marche)
    valider_lien(lien, tid)
    # Jamais le lien complet (il porte le tracking_id) : seulement la preuve de forme.
    jlog("lien d'affiliation taggé valide généré (tag present, %d car., marche %s, sans raccourcisseur)"
         % (len(tid), marche))
    print("OK amazon-associates : lien taggé valide, attribution operationnelle")
    return 0


if __name__ == "__main__":
    sys.exit(main())
AAPY
      }

      resources {
        cpu    = 100
        memory = 64
      }

      logs {
        max_files     = 1
        max_file_size = 1
      }
    }
  }
}
