#!/usr/bin/env python3
"""Sonde de travail (canari) du module 585 (serveur MCP du projet Prometheus, prometheus/prometheus-mcp) : pousse le
battement Gatus modules_canari-prometheus-mcp.

Lancee toutes les 10 min (heure de Toronto) par le job Nomad raw_exec nomad/jobs/prometheus-mcp-canari.nomad.hcl, sur
la tour, avec le Python systeme. Elle prouve le VRAI metier du module : une VRAIE requete PromQL passee par le chemin
MCP du serveur (Streamable HTTP, /mcp) rend une mesure numerique. Elle ouvre une session MCP (initialize +
notifications/initialized), appelle l'outil « query » avec count(up), lit la reponse, puis pousse a Gatus (tunnel
gatus-vers-tour, 127.0.0.1:18090) success=true seulement si le chemin MCP->Prometheus rend une mesure numerique finie ;
sinon success=false avec la raison. Gatus (VPS) lit ce battement, Prometheus le scrape -> SLO
prometheus-mcp-outils-reussis (slo/prometheus-mcp.yaml). 35 min sans battement = rouge (dead-man, fenetre de la fiche).

Pourquoi un appel CONTROLE et non le trafic client : l'ancien SLI « travail » lisait TOUS les appels d'outils du serveur
(prom_mcp_tool_calls_failed_total / prom_mcp_tool_call_duration_seconds). Une requete cliente mal formee (matcher ou
PromQL faux) que le serveur rejette A RAISON comptait alors comme une panne du serveur. count(up) est honnete : le
serveur MCP interroge le Prometheus de la tour (la seule source des mesures) et rend le nombre de cibles vues ; le
canari mesure donc le chemin MCP->Prometheus lui-meme, pas les fautes des appelants.

Reprise bornee (02/01, issue 723) : quand Nomad remplace le serveur, il est injoignable une a deux minutes. Une connexion
refusee ou coupee est donc retentee (ESSAIS fois, toutes les PAUSE_S secondes) avant de dire rouge. Une reponse du
serveur, meme mauvaise (statut HTTP d'erreur, outil en erreur, mesure vide), n'est jamais retentee : rouge tout de suite.

La logique de VERIFICATION (mesure_ok, _evenement_sse) n'utilise que la bibliotheque standard : testable hors ligne,
sans serveur MCP (tests/test_prometheus_mcp_canari.py). Le module n'importe aucun paquet tiers : le test rouge/vert
tourne partout.
"""
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request

MCP_URL = "http://100.64.0.2:8021/mcp"   # serveur MCP Prometheus (job prometheus-mcp), adresse du maillage de la tour
REQUETE = "count(up)"                     # vraie requete : nombre de cibles vues par Prometheus (>= 1 s'il scrape)
PROTO = "2025-06-18"                       # version du protocole MCP (transport Streamable HTTP)
ESSAIS = 13                               # 12 pauses de 10 s : 2 min, la plus longue coupure lue le 02/01 tient dedans
PAUSE_S = 10
RE_MESURE = re.compile(r"=>\s*(\S+)\s*@")  # rendu texte de l'outil query : « {labels} => <valeur> @[horodatage] »


def mesure_ok(texte_outil):
    """(ok, raison) : vrai si la reponse de l'outil query rend une vraie mesure numerique finie.

    texte_outil est le JSON rendu par l'outil « query » du serveur : {"result": "{} => 47 @[...]", "warnings": null}.
    Prouve que le chemin MCP->Prometheus a evalue une requete et rendu un nombre, pas une erreur ni du vide. Ne depend
    d'aucun paquet tiers : teste la LOGIQUE, hors ligne."""
    try:
        paquet = json.loads(texte_outil)
    except (ValueError, TypeError):
        return False, "reponse query non-JSON"
    if not isinstance(paquet, dict):
        return False, "reponse query sans objet"
    brut = paquet.get("result")
    if not isinstance(brut, str) or not brut.strip():
        return False, "champ result vide (aucune mesure rendue)"
    m = RE_MESURE.search(brut)
    if not m:
        return False, "aucune mesure (=> N @) dans %r" % brut[:60]
    try:
        valeur = float(m.group(1))
    except ValueError:
        return False, "mesure non numerique %r" % m.group(1)[:20]
    if not math.isfinite(valeur):
        return False, "mesure non finie (%s)" % m.group(1)[:20]
    return True, "mesure %g rendue par le chemin MCP->Prometheus (%s)" % (valeur, brut[:40])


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


def appelle_query(url, requete, timeout=25):
    """Ouvre une session MCP (Streamable HTTP) et appelle l'outil « query » ; rend le texte JSON de l'outil.

    Toute panne (HTTP, protocole MCP, outil en erreur) leve une exception, comptee comme sonde rouge avec sa raison."""
    statut, entetes, corps = _poste(url, {
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": PROTO, "capabilities": {},
                   "clientInfo": {"name": "canari-prometheus-mcp", "version": "1"}}}, timeout=timeout)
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
        "params": {"name": "query", "arguments": {"query": requete}}}, session=session, timeout=timeout)
    if statut != 200:
        raise RuntimeError("tools/call HTTP %s" % statut)
    reponse = _evenement_sse(corps)
    if reponse.get("error"):
        raise RuntimeError("query: %s" % reponse["error"])
    resultat = reponse.get("result") or {}
    if resultat.get("isError"):
        raise RuntimeError("outil query en erreur")
    for item in resultat.get("content", []):
        if isinstance(item, dict) and item.get("type") == "text":
            return item.get("text", "")
    raise RuntimeError("reponse query sans contenu texte")


def appelle_avec_reprise(url, requete):
    """appelle_query, retente seulement quand le serveur est injoignable (connexion refusee, coupee ou sans reponse).

    HTTPError herite de OSError : elle est relancee d'abord, parce qu'un serveur qui repond une erreur n'est pas absent."""
    for essai in range(1, ESSAIS + 1):
        try:
            return appelle_query(url, requete)
        except urllib.error.HTTPError:
            raise
        except OSError as e:
            if essai == ESSAIS:
                raise
            print("essai %d sur %d : serveur injoignable (%s), reprise dans %d s" % (essai, ESSAIS, e, PAUSE_S))
            time.sleep(PAUSE_S)


def main():
    url = os.environ.get("MCP_URL", MCP_URL)
    requete = os.environ.get("MCP_REQUETE", REQUETE)
    gatus = os.environ.get("GATUS_URL", "http://127.0.0.1:18090")
    cle = os.environ.get("GATUS_CLE", "modules_canari-prometheus-mcp")
    token = os.environ.get("GATUS_TOKEN", "")
    try:
        texte = appelle_avec_reprise(url, requete)
        ok, raison = mesure_ok(texte)
    except Exception as e:  # noqa: BLE001 - toute panne (reseau, protocole MCP, outil) = sonde rouge, avec la raison
        ok, raison = False, "%s-%s" % (type(e).__name__, str(e)[:60])
    print("PROMETHEUS_MCP_CANARI %s : %s" % ("OK" if ok else "ECHEC", raison))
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
