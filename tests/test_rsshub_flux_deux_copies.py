"""Issue #1122 : avec 2 copies de RSSHub (autoscaler, #1118), la sonde rsshub-flux reçoit une seule adresse valide.

Rouge sur main : la boucle « range nomadService » écrit RSSHUB_URL pour chaque copie, sans saut de ligne, donc deux
adresses collées. Vert ici : seule la première copie (indice 0) est écrite."""
import re

from conftest import RACINE

JOB = RACINE + "/nomad/jobs/rsshub-flux.nomad.hcl"


def test_une_seule_adresse_rsshub_avec_deux_copies():
    with open(JOB, encoding="utf-8") as f:
        lignes = [x.strip() for x in f if 'nomadService "rsshub"' in x and not x.strip().startswith("#")]
    assert len(lignes) == 1, lignes
    motif = (r'\{\{ range \$i, \$s := nomadService "rsshub" \}\}\{\{ if eq \$i 0 \}\}'
             r'RSSHUB_URL=http://\{\{ \$s\.Address \}\}:\{\{ \$s\.Port \}\}\{\{ end \}\}\{\{ end \}\}')
    assert re.fullmatch(motif, lignes[0]), "2 copies de RSSHub donneraient 2 adresses collées : " + lignes[0]
