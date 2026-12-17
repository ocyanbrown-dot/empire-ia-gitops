#!/usr/bin/env python3
"""Canari de Prefect (charte des statuts, condition d) : une exécution vide toutes les 10 minutes sur la file de chaque
machine du pool « eau ». Il prouve de bout en bout que le serveur planifie, que le worker de la machine prend et termine,
et que l'exporteur officiel (PrefectHQ/prometheus-prefect-exporter) compte l'exécution. Prometheus lit le résultat.

Colle seulement : un flux vide et la déclaration officielle Flow.from_source().deploy(interval=...).

  canari_prefect.py --deployer --pool eau --file tour --dossier ~/empire-ia/prefect-canari
  canari_prefect.py --tester      essai sans serveur ; imprime CANARI_OK
"""
import argparse
import os
import sys

NOM_FLUX = "canari"
ENTREE = "canari_prefect.py:canari"
INTERVALLE_S = 600

try:
    from prefect import flow
except ImportError:  # --tester hors de l'environnement de Prefect
    flow = None

if flow is not None:
    @flow(name=NOM_FLUX, log_prints=False, retries=0)
    def canari():
        return "ok"
else:
    canari = None


def deployer(pool, file, dossier):
    if flow is None:
        raise SystemExit("Prefect introuvable dans ce Python")
    if not os.path.isfile(os.path.join(dossier, "canari_prefect.py")):
        raise SystemExit("canari_prefect.py absent de %s" % dossier)
    f = flow.from_source(source=dossier, entrypoint=ENTREE)
    ident = f.deploy(name="canari-%s" % file, work_pool_name=pool, work_queue_name=file, interval=INTERVALLE_S,
                     print_next_steps=False, ignore_warnings=True)
    print("CANARI canari/canari-%s id=%s pool=%s file=%s toutes les %d s" % (file, ident, pool, file, INTERVALLE_S))


def analyser(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--deployer", action="store_true", required=True)
    ap.add_argument("--pool", required=True)
    ap.add_argument("--file", required=True)
    ap.add_argument("--dossier", required=True)
    return ap.parse_args(argv)


def tester():
    ko = []
    a = analyser(["--deployer", "--pool", "eau", "--file", "tour", "--dossier", "/x"])
    if (a.pool, a.file, a.dossier) != ("eau", "tour", "/x"):
        ko.append("arguments")
    if ENTREE.split(":")[1] != NOM_FLUX or INTERVALLE_S > 900:
        ko.append("entree ou intervalle")
    if canari is not None and canari.fn() != "ok":
        ko.append("flux")
    print("CANARI_OK" if not ko else "CANARI_KO " + " ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    args = analyser(sys.argv[1:])
    deployer(args.pool, args.file, os.path.abspath(os.path.expanduser(args.dossier)))
