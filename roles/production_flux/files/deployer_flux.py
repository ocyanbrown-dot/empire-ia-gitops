#!/usr/bin/env python3
"""Déploie le flux « etape » sur un pool Prefect (PrefectHQ/prefect, API officielle Flow.from_source().deploy()).

Colle seulement : aucune logique de production ici. Un déploiement par machine : etape/<pool>, code lu dans le dossier
local de cette machine (le même fichier flux_reel.py posé par GitOps sur chaque machine).

  deployer_flux.py --pool tour --dossier /home/godadmin/empire-ia/prefect
  deployer_flux.py --tester      essai sans serveur : vérifie les arguments et l'entrée du flux ; imprime DEPLOI_OK
"""
import argparse
import os
import sys

ENTREE = "flux_reel.py:etape"


def assurer_pool(nom):
    """Crée le pool de type process s'il manque (le worker de la machine le crée aussi ; ici pour l'ordre de pose)."""
    from prefect.client.orchestration import get_client
    from prefect.client.schemas.actions import WorkPoolCreate
    from prefect.exceptions import ObjectAlreadyExists
    with get_client(sync_client=True) as c:
        try:
            c.create_work_pool(WorkPoolCreate(name=nom, type="process"))
            return "créé"
        except ObjectAlreadyExists:
            return "déjà là"


def deployer(pool, dossier):
    from prefect import flow
    if not os.path.isfile(os.path.join(dossier, "flux_reel.py")):
        raise SystemExit("flux_reel.py absent de %s : le rôle production_flux doit le poser d'abord" % dossier)
    etat_pool = assurer_pool(pool)
    f = flow.from_source(source=dossier, entrypoint=ENTREE)
    ident = f.deploy(name=pool, work_pool_name=pool, print_next_steps=False, ignore_warnings=True)
    print("DEPLOI etape/%s id=%s pool=%s (%s) dossier=%s" % (pool, ident, pool, etat_pool, dossier))


def tester():
    ko = []
    if ENTREE.split(":")[1] != "etape":
        ko.append("entree")
    p = argparse.ArgumentParser()
    p.add_argument("--pool")
    p.add_argument("--dossier")
    a = p.parse_args(["--pool", "tour", "--dossier", "/x"])
    if (a.pool, a.dossier) != ("tour", "/x"):
        ko.append("arguments")
    print("DEPLOI_OK" if not ko else "DEPLOI_KO " + " ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", required=True)
    ap.add_argument("--dossier", required=True)
    args = ap.parse_args()
    deployer(args.pool, os.path.abspath(os.path.expanduser(args.dossier)))
