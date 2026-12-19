"""cAdvisor freiné par sa part Nomad (diagnosing-bugs, mesure lue le 19/12 17:58Z dans etat/garde_derive.txt).

À 100 MHz avec cpu_hard_limit, cAdvisor tournait au plafond (VPS 108,7 MHz, tour 145,5 MHz) et le noyau le freinait
(1 553 s et 10 168 s freinées par heure) : sa collecte dépassait les 10 s permis (VPS 55 % réussies, tour 0 %), le SLO
cadvisor-mesure-des-services et la collecte de Prometheus brûlaient. Rouge sur main : part du groupe docker à 100 MHz."""
import os
import re

from conftest import RACINE


def test_part_du_groupe_docker_au_dessus_de_la_mesure_freinee():
    texte = open(os.path.join(RACINE, "nomad/jobs/cadvisor.nomad.hcl"), encoding="utf-8").read()
    docker = texte.split('group "docker"')[1].split('group "binaire"')[0]
    part = int(re.search(r"^\s*cpu\s*=\s*(\d+)", docker, re.M).group(1))
    # Au moins 2,5 fois le pic freiné mesuré (145,5 MHz) : marge pour la collecte de toutes les unités de la tour.
    assert part >= 400
    assert "cpu_hard_limit = true" in docker
