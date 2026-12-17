#!/usr/bin/env python3
"""NIVEAU 0 : enchainement fixe (t_dbd9e3e1, t_bd847f56). Versionne dans empire-ia-gitops (roles/hermes_plugins, ADR 0013),
depose par ansible : ne pas modifier ici. Deployment Prefect officiel « garde-kanban-canari/horaire » (pool eau, file vps, 3600 s).
Deux controles, zero appel de modele, chacun pointe sa sonde Gatus :
  1. preuves/preuve_crochet_garde_kanban.sh : rejoue le shell hook Hermes kanban_complete (`hermes hooks test`) -> garde-kanban-canari ;
  2. canari_final_kanban.py : message final « Fait. CANARI-GARDE-FINAL » d'un worker kanban passe par le crochet officiel
     transform_llm_output (plugin empire-garde-sortie) et doit etre reecrit + journalise -> garde-final-kanban.
Les deux tournent a chaque passage ; le flow est en echec si l'un des deux sort != 0.
Installation (idempotente, faite par ansible) : <python de Prefect> flow_canari_garde.py --installer"""
import os, subprocess, sys
from prefect import flow, get_run_logger

D = os.path.dirname(os.path.abspath(__file__))
CONTROLES = [
    ("crochet kanban_complete (t_dbd9e3e1)",
     ["/usr/bin/bash", os.path.expanduser("~/empire-ia/preuves/preuve_crochet_garde_kanban.sh")]),
    ("message final kanban, crochet transform_llm_output (t_bd847f56)",
     [sys.executable, os.path.join(D, "canari_final_kanban.py")]),
]


@flow(name="garde-kanban-canari", log_prints=True)
def garde_kanban_canari():
    log = get_run_logger()
    echecs = []
    for nom, argv in CONTROLES:
        try:
            r = subprocess.run(argv, capture_output=True, text=True, timeout=300)
            rc, sortie = r.returncode, (r.stdout + r.stderr)
        except Exception as e:
            rc, sortie = -1, repr(e)
        log.info("%s : rc=%s\n%s", nom, rc, sortie[-3000:])
        if rc != 0:
            echecs.append(f"{nom} rc={rc} : {sortie[-500:]}")
    if echecs:
        raise RuntimeError("canari garde kanban en echec : " + " || ".join(echecs))
    return 0


if __name__ == "__main__" and "--installer" in sys.argv:
    os.environ["PREFECT_API_URL"] = os.environ.get("PREFECT_API_URL") or "http://127.0.0.1:4200/api"
    flow.from_source(source=D, entrypoint="flow_canari_garde.py:garde_kanban_canari").deploy(
        name="horaire", work_pool_name="eau", work_queue_name="vps", interval=3600, build=False, push=False,
        description="canaris t_dbd9e3e1 + t_bd847f56 (ADR 0013) : faux kanban_complete sans preuve bloque par le shell hook, "
                    "et faux message final kanban « Fait. » reecrit par transform_llm_output ; zero appel de modele")
    print("DEPLOIEMENT_OK")
