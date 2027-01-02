#!/usr/bin/env python3
"""Sonde de travail (canari) du module 176 (shopify-mcp, GeLi2001/shopify-mcp) : pousse le battement Gatus
modules_canari-shopify-mcp.

Lancee toutes les 30 min (heure de Toronto) par le job Nomad raw_exec nomad/jobs/canari-shopify-mcp.nomad.hcl, sur la
tour, avec le Python systeme. Elle prouve le VRAI metier du module : une lecture temoin de la boutique Shopify passee par
le chemin MCP du serveur (serveur stdio GeLi2001/shopify-mcp expose en Streamable HTTP par supergateway, /mcp) rend un
produit. Elle ouvre une session MCP (initialize + notifications/initialized), appelle l'outil de lecture des produits
(get-product-by-id sur un GID connu si SHOPIFY_PRODUIT_GID est pose, sinon get-products), lit la reponse, puis pousse a
Gatus (tunnel gatus-vers-tour, 127.0.0.1:18090) success=true seulement si un produit Shopify revient (un
gid://shopify/Product/... ou un produit avec un titre) ; sinon rouge tout de suite avec la raison. Gatus (VPS) lit ce
battement, Prometheus le scrape -> SLO shopify-mcp-travail (slo/shopify-mcp.yaml). 70 min sans battement = rouge
(dead-man, fenetre de la fiche > cadence 30 min).

EN ATTENTE DES CLES : le serveur shopify-mcp quitte (process.exit 1) sans SHOPIFY_ACCESS_TOKEN/MYSHOPIFY_DOMAIN, et ces
cles vivent dans OpenBao (secret/data/fournisseurs/shopify), deposees par Ocyan. Tant qu'elles manquent, le service est
dormant (count=0) : le canari ne peut pas lire de produit et reste rouge honnete (aucune fausse reussite). L'EN SERVICE
plein exige les cles ; voir docs/erreurs_connues/shopify_mcp.md.

La logique de VERIFICATION (produit_ok) n'utilise que la bibliotheque standard : testable hors ligne, sans serveur MCP
(tests/test_shopify_mcp_canari.py). Le module n'importe aucun paquet tiers : le test rouge/vert tourne partout.
"""
import json
import os
import re
import sys
import urllib.request

MCP_URL = "http://127.0.0.1:8176/mcp"      # serveur shopify-mcp (supergateway Streamable HTTP) ; vraie adresse rendue
                                           # au runtime par le gabarit nomadService dans le job (env MCP_URL)
PROTO = "2025-06-18"                        # version du protocole MCP (transport Streamable HTTP)
RE_GID = re.compile(r"gid://shopify/Product/\d+")   # identifiant d'un produit Shopify (GraphQL GID)


def produit_ok(texte_outil):
    """(ok, raison) : vrai si la reponse de l'outil de lecture rend au moins un vrai produit Shopify.

    texte_outil est le texte (souvent du JSON) rendu par l'outil get-product-by-id / get-products du serveur. On accepte
    deux preuves de produit : un GID de produit (gid://shopify/Product/<n>), ou un objet/liste avec un champ id + title
    non vides. Prouve que le chemin MCP->API Admin Shopify a rendu une vraie donnee de boutique, pas une erreur ni du
    vide. Ne depend d'aucun paquet tiers : teste la LOGIQUE, hors ligne."""
    if not isinstance(texte_outil, str) or not texte_outil.strip():
        return False, "reponse de l'outil vide (aucun produit rendu)"
    # Preuve directe : un GID de produit dans le texte rendu.
    m = RE_GID.search(texte_outil)
    if m:
        return True, "produit rendu par le chemin MCP->Shopify (%s)" % m.group(0)
    # Sinon, tenter le JSON : un produit (objet) ou une liste de produits non vide, avec id + title.
    try:
        paquet = json.loads(texte_outil)
    except (ValueError, TypeError):
        return False, "aucun GID produit et reponse non-JSON (%r)" % texte_outil[:60]
    produits = paquet
    if isinstance(paquet, dict):
        for cle in ("products", "data", "edges", "nodes"):
            if isinstance(paquet.get(cle), list):
                produits = paquet[cle]
                break
        else:
            produits = [paquet]
    if not isinstance(produits, list) or not produits:
        return False, "aucun produit dans la reponse (%r)" % texte_outil[:60]
    p0 = produits[0]
    if isinstance(p0, dict) and p0.get("node"):          # forme GraphQL edges[].node
        p0 = p0["node"]
    if isinstance(p0, dict) and p0.get("id") and p0.get("title"):
        return True, "produit rendu : %s (%s)" % (str(p0.get("title"))[:30], str(p0.get("id"))[:40])
    return False, "premier element sans id+title (%r)" % str(p0)[:60]


def _nettoie(texte):
    """Raison reduite a des caracteres surs pour le parametre error de l'URL Gatus."""
    return re.sub(r"[^A-Za-z0-9.]+", "-", str(texte)).strip("-")[:48] or "echec"


def pousse(gatus_url, cle, token, succes, erreur=""):
    """POST du battement a l'external-endpoint Gatus ; renvoie le code HTTP."""
    if succes:
        q = "success=true"
    else:
        q = "success=false&error=%s" % _nettoie(erreur)
    url = "%s/api/v1/endpoints/%s/external?%s" % (gatus_url.rstrip("/"), cle, q)
    req = urllib.request.Request(url, method="POST", headers={"Authorization": "Bearer %s" % token})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.status


def _evenement_sse(corps):
    """Premier objet JSON-RPC d'un corps SSE (« event: message » / « data: {...} ») ou d'un corps JSON nu."""
    for ligne in corps.splitlines():
        ligne = ligne.strip()
        if ligne.startswith("data:"):
            charge = ligne[5:].strip()
            if charge and charge != "[DONE]":
                return json.loads(charge)
    corps = corps.strip()
    if corps:
        return json.loads(corps)
    raise ValueError("reponse MCP vide")


def _poste(url, corps, session=None, timeout=25):
    """POST JSON-RPC au serveur MCP (Streamable HTTP) ; rend (statut, entetes, corps texte)."""
    data = json.dumps(corps).encode()
    entetes = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if session:
        entetes["Mcp-Session-Id"] = session
    req = urllib.request.Request(url, data=data, method="POST", headers=entetes)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.headers, r.read().decode("utf-8", "replace")


def lit_produit(url, outil, arguments, timeout=25):
    """Ouvre une session MCP (Streamable HTTP) et appelle l'outil de lecture ; rend le texte rendu par l'outil.

    Toute panne (HTTP, protocole MCP, outil en erreur) leve une exception, comptee comme sonde rouge avec sa raison."""
    statut, entetes, corps = _poste(url, {
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": PROTO, "capabilities": {},
                   "clientInfo": {"name": "canari-shopify-mcp", "version": "1"}}}, timeout=timeout)
    if statut != 200:
        raise RuntimeError("initialize HTTP %s" % statut)
    depart = _evenement_sse(corps)
    if depart.get("error"):
        raise RuntimeError("initialize: %s" % depart["error"])
    session = entetes.get("Mcp-Session-Id")
    # Notification « initialized » (le serveur repond 202, sans corps) avant tout appel d'outil.
    _poste(url, {"jsonrpc": "2.0", "method": "notifications/initialized"}, session=session, timeout=timeout)
    statut, _ent, corps = _poste(url, {
        "jsonrpc": "2.0", "id": 2, "method": "tools/call",
        "params": {"name": outil, "arguments": arguments}}, session=session, timeout=timeout)
    if statut != 200:
        raise RuntimeError("tools/call HTTP %s" % statut)
    reponse = _evenement_sse(corps)
    if reponse.get("error"):
        raise RuntimeError("%s: %s" % (outil, reponse["error"]))
    resultat = reponse.get("result") or {}
    if resultat.get("isError"):
        raise RuntimeError("outil %s en erreur" % outil)
    for item in resultat.get("content", []):
        if isinstance(item, dict) and item.get("type") == "text":
            return item.get("text", "")
    raise RuntimeError("reponse %s sans contenu texte" % outil)


def main():
    url = os.environ.get("MCP_URL", MCP_URL)
    gid = os.environ.get("SHOPIFY_PRODUIT_GID", "").strip()
    gatus = os.environ.get("GATUS_URL", "http://127.0.0.1:18090")
    cle = os.environ.get("GATUS_CLE", "modules_canari-shopify-mcp")
    token = os.environ.get("GATUS_TOKEN", "")
    if gid:
        outil, arguments = "get-product-by-id", {"productId": gid}
    else:
        # Sans GID temoin pose, lecture d'une petite liste : au moins un produit doit revenir.
        outil, arguments = "get-products", {"limit": 1}
    try:
        texte = lit_produit(url, outil, arguments)
        ok, raison = produit_ok(texte)
    except Exception as e:  # noqa: BLE001 - toute panne (reseau, protocole MCP, outil) = sonde rouge, avec la raison
        ok, raison = False, "%s-%s" % (type(e).__name__, str(e)[:60])
    print("SHOPIFY_MCP_CANARI %s (%s) : %s" % ("OK" if ok else "ECHEC", outil, raison))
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
