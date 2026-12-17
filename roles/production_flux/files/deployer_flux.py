#!/usr/bin/env python3
"""Déploie le flux « etape » sur un pool Prefect (PrefectHQ/prefect, API officielle Flow.from_source().deploy()).

Colle seulement : aucune logique de production ici. Lot « eau » (17/12) : un seul pool « eau » ; un déploiement par
machine, etape/<file>, posé sur la file de cette machine (work_queue_name) ; la tour pose aussi etape/commun sur la file
commune, que tous les workers écoutent (le travail sans machine imposée part au premier qui a une place, donc en
proportion de sa limite). Code lu dans le dossier local (le même flux_reel.py posé par GitOps sur chaque machine).

  deployer_flux.py --pool eau --file tour --commune commun --dossier /home/godadmin/empire-ia/prefect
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


def deployer(pool, files, dossier):
    from prefect import flow
    if not os.path.isfile(os.path.join(dossier, "flux_reel.py")):
        raise SystemExit("flux_reel.py absent de %s : le rôle production_flux doit le poser d'abord" % dossier)
    etat_pool = assurer_pool(pool)
    for file in files:
        f = flow.from_source(source=dossier, entrypoint=ENTREE)
        ident = f.deploy(name=file, work_pool_name=pool, work_queue_name=file, print_next_steps=False, ignore_warnings=True)
        print("DEPLOI etape/%s id=%s pool=%s (%s) file=%s dossier=%s" % (file, ident, pool, etat_pool, file, dossier))


def tester():
    ko = []
    if ENTREE.split(":")[1] != "etape":
        ko.append("entree")
    p = argparse.ArgumentParser()
    a = analyser(["--pool", "eau", "--file", "tour", "--commune", "commun", "--dossier", "/x"])
    if (a.pool, files_de(a), a.dossier) != ("eau", ["tour", "commun"], "/x"):
        ko.append("arguments")
    if files_de(analyser(["--pool", "eau", "--file", "vps", "--dossier", "/x"])) != ["vps"]:
        ko.append("file seule")
    print("DEPLOI_OK" if not ko else "DEPLOI_KO " + " ".join(ko))
    return 0 if not ko else 3


def analyser(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", required=True)
    ap.add_argument("--file", required=True, help="file de cette machine dans le pool (vps, tour, portable)")
    ap.add_argument("--commune", help="file commune à déployer aussi (une seule machine le fait)")
    ap.add_argument("--dossier", required=True)
    return ap.parse_args(argv)


def files_de(a):
    return [a.file] + ([a.commune] if a.commune else [])


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    args = analyser(sys.argv[1:])
    deployer(args.pool, files_de(args), os.path.abspath(os.path.expanduser(args.dossier)))
