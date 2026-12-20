#!/usr/bin/env python3
"""Fonctions de Gatus portées par le job Nomad gatus-fonctions (fiches 55 et 108 de docs/SLO_MODULES.json).

Deux modes, bibliothèque standard seulement (image officielle python:3.12-slim) :

  extraire FICHES.json  -> écrit sur la sortie le plan compact {numero: [noms de sondes]} des fiches décidées, lu par le
                           job dans sa variable Nomad (la fiche complète pèse près de 1 Mo, au-delà de la limite des
                           variables Nomad).
  servir                -> sert /metrics (Prometheus de la tour le lit par nomad_sd_configs, étiquette prometheus) :
      * fiche 108 : toutes les 5 min, lit l'API officielle de Gatus (/api/v1/endpoints/statuses) et compte les fiches
        décidées sans sonde à condition [BODY] ni battement de résultat (external-endpoint). Une sonde compte si le
        dernier résultat lu porte une condition sur [BODY] (len([BODY]) compris) ; un battement compte s'il a des
        résultats sans conditions (forme des external-endpoints dans l'API).
      * fiche 55 : battement témoin canari-battement-manque (heartbeat de 10 min) poussé une fois sur deux, aux minutes
        0, 20 et 40 de chaque heure ; Gatus doit le marquer rouge 10 min après chaque poussée.

Erreurs connues (TwiN/gatus) : clé d'un external-endpoint = <groupe>_<nom> (README) ; jeton en « Authorization: Bearer »
(README) ; battement pas planifié juste après un redémarrage de Gatus (#1237) : le compteur d'échecs du témoin est lu
sur 1 h, pas sur 10 min.
"""
import json
import os
import re
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CHAMPS_SONDES = ("sonde_sante", "sonde_slo", "sonde_canari")
NOM_DANS_PREUVE = re.compile(r'name=\\?"([^"\\]+)')


def extraire(fiches):
    """Plan {numero: [sondes]} des fiches décidées et non retirées (noms dans les champs sonde_* et dans la preuve)."""
    modules = fiches["modules"] if isinstance(fiches, dict) else fiches
    plan = {}
    for m in modules:
        if m.get("decision") != "décidé" or m.get("retire") is not None:
            continue
        noms = {m.get(k) for k in CHAMPS_SONDES} - {"", None}
        noms |= set(NOM_DANS_PREUVE.findall(json.dumps(m.get("preuve", {}), ensure_ascii=False)))
        cle = str(m["numero"])
        plan[cle] = sorted(set(plan.get(cle, [])) | noms)
    return plan


def sondes_fonctionnelles(statuts):
    """Noms des sondes de Gatus qui lisent le corps de la réponse ou sont des battements de résultat."""
    ok = set()
    for e in statuts:
        resultats = e.get("results") or []
        if not resultats:
            continue
        conditions = [c.get("condition", "") for c in (resultats[-1].get("conditionResults") or [])]
        if not conditions or any("[BODY]" in c for c in conditions):
            ok.add(e.get("name", ""))
    return ok


def couverture(plan, statuts):
    """(fiches décidées, fiches sans sonde au corps ni battement, liste triée des numéros manquants)."""
    ok = sondes_fonctionnelles(statuts)
    manquants = sorted((n for n, noms in plan.items() if not set(noms) & ok), key=lambda n: int(n) if n.isdigit() else 0)
    return len(plan), len(manquants), manquants


def doit_pousser(minute):
    """Une fois sur deux par intervalle de 10 min : minutes 0-9, 20-29 et 40-49 de chaque heure."""
    return (minute // 10) % 2 == 0


class Etat:
    def __init__(self):
        self.verrou = threading.Lock()
        self.valeurs = {}

    def poser(self, **kw):
        with self.verrou:
            self.valeurs.update(kw)

    def texte(self):
        with self.verrou:
            v = dict(self.valeurs)
        lignes = [
            "# HELP empire_sondes_corps_fiches Fiches décidées de docs/SLO_MODULES.json (fiche 108).",
            "# TYPE empire_sondes_corps_fiches gauge",
            f"empire_sondes_corps_fiches {v.get('fiches', 0)}",
            "# HELP empire_sondes_corps_manquantes Fiches décidées sans sonde Gatus au corps ni battement (fiche 108).",
            "# TYPE empire_sondes_corps_manquantes gauge",
        ]
        if v.get("lecture_ok"):
            lignes.append(f"empire_sondes_corps_manquantes {v.get('manquantes', 0)}")
        lignes += [
            "# HELP empire_sondes_corps_lecture_ok 1 si la dernière lecture de l'API de Gatus a réussi.",
            "# TYPE empire_sondes_corps_lecture_ok gauge",
            f"empire_sondes_corps_lecture_ok {1 if v.get('lecture_ok') else 0}",
            "# HELP empire_battement_temoin_poussees_total Poussées réussies du battement témoin (fiche 55).",
            "# TYPE empire_battement_temoin_poussees_total counter",
            f"empire_battement_temoin_poussees_total {v.get('poussees', 0)}",
            "# HELP empire_battement_temoin_echecs_total Poussées refusées ou injoignables du battement témoin.",
            "# TYPE empire_battement_temoin_echecs_total counter",
            f"empire_battement_temoin_echecs_total {v.get('echecs', 0)}",
        ]
        return "\n".join(lignes) + "\n"


def boucle_couverture(etat, gatus, plan_fichier, pas=300):
    while True:
        try:
            plan = json.load(open(plan_fichier, encoding="utf-8"))
            with urllib.request.urlopen(gatus + "/api/v1/endpoints/statuses?page=1&pageSize=1000", timeout=30) as r:
                statuts = json.load(r)
            fiches, manquantes, liste = couverture(plan, statuts)
            etat.poser(fiches=fiches, manquantes=manquantes, lecture_ok=True)
            print(f"couverture : {manquantes} fiches sur {fiches} sans sonde au corps : {' '.join(liste)}", flush=True)
        except Exception as e:  # noqa: BLE001 - la lecture ratée se voit dans lecture_ok, jamais comme un 0
            etat.poser(lecture_ok=False)
            print(f"couverture illisible : {e}", file=sys.stderr, flush=True)
        time.sleep(pas)


def boucle_temoin(etat, gatus, cle, jeton):
    derniere = None
    while True:
        t = time.gmtime()
        tranche = (t.tm_yday, t.tm_hour, t.tm_min // 10)
        if doit_pousser(t.tm_min) and tranche != derniere:
            derniere = tranche
            req = urllib.request.Request(f"{gatus}/api/v1/endpoints/{cle}/external?success=true", method="POST",
                                         headers={"Authorization": "Bearer " + jeton})
            try:
                with urllib.request.urlopen(req, timeout=15) as r:
                    r.read()
                etat.poser(poussees=etat.valeurs.get("poussees", 0) + 1)
                print(f"témoin poussé ({cle})", flush=True)
            except Exception as e:  # noqa: BLE001
                etat.poser(echecs=etat.valeurs.get("echecs", 0) + 1)
                print(f"témoin refusé ({cle}) : {e}", file=sys.stderr, flush=True)
        time.sleep(20)


def servir():
    etat = Etat()
    gatus = os.environ.get("GATUS_URL", "http://127.0.0.1:18090")
    threading.Thread(target=boucle_couverture, args=(etat, gatus, os.environ["PLAN_SONDES"]), daemon=True).start()
    threading.Thread(target=boucle_temoin, daemon=True, args=(
        etat, gatus, os.environ.get("CLE_TEMOIN", "verite_canari-battement-manque"), os.environ["GATUS_TOKEN"])).start()

    class Page(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - nom imposé par http.server
            corps = etat.texte().encode() if self.path.startswith("/metrics") else b"gatus-fonctions\n"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4")
            self.end_headers()
            self.wfile.write(corps)

        def log_message(self, *a):
            pass

    ThreadingHTTPServer((os.environ.get("ADRESSE", "127.0.0.1"), int(os.environ["NOMAD_PORT_metrics"])), Page).serve_forever()


if __name__ == "__main__":
    if sys.argv[1:2] == ["extraire"]:
        json.dump(extraire(json.load(open(sys.argv[2], encoding="utf-8"))), sys.stdout, ensure_ascii=False,
                  separators=(",", ":"), sort_keys=True)
    elif sys.argv[1:2] == ["servir"]:
        servir()
    else:
        sys.exit("usage : gatus_fonctions.py extraire FICHES.json | servir")
