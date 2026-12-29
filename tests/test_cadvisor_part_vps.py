"""cAdvisor absent du VPS (diagnosing-bugs, mesures Prometheus du 29/12, issue #723).

Reposé à 400 MHz vers 03:26Z, cAdvisor ne tenait plus sur le VPS (200 MHz non alloués) : 1 copie en attente, plus aucune
mesure de conteneur, sonde docker-conteneurs-attendus rouge. À 80 MHz, 99,9 % de collectes réussies sur les 12 h d'avant,
2,2 s au plus. Rouge sur main : aucun groupe propre au VPS, la part de 400 MHz vaut partout."""
import os
import re

from conftest import RACINE

VPS = r'attribute = "\$\{node\.unique\.name\}"\s*\n\s*'


def groupe(nom):
    with open(os.path.join(RACINE, "nomad/jobs/cadvisor.nomad.hcl"), encoding="utf-8") as f:
        texte = f.read()
    morceaux = texte.split('\n  group "%s" {' % nom)
    assert len(morceaux) == 2, "groupe %s absent ou en double" % nom
    return morceaux[1].split("\n  group ")[0]


def part(bloc):
    return int(re.search(r"(?m)^\s*cpu\s*=\s*(\d+)", bloc).group(1))


def test_le_vps_a_une_part_qui_tient_dans_sa_place_libre():
    vps = groupe("docker_vps")
    assert re.search(VPS + r'value\s*=\s*"vps"', vps)
    assert "cpu_hard_limit = true" in vps
    assert 80 <= part(vps) <= 200


def test_une_seule_copie_par_machine():
    """Le groupe commun écarte le VPS, sinon deux cAdvisor y seraient demandés."""
    assert re.search(VPS + r'operator\s*=\s*"!="\s*\n\s*value\s*=\s*"vps"', groupe("docker"))
    assert part(groupe("docker")) >= 400


def test_meme_reglage_que_le_groupe_commun():
    """Seules la contrainte de machine et la part de CPU changent entre les deux groupes Docker."""
    def tache(nom):
        bloc = groupe(nom)
        bloc = bloc[bloc.index("network {"):]
        lignes = [x.strip() for x in bloc.splitlines()]
        return [x for x in lignes if x and not x.startswith("#") and not re.match(r"cpu\s*=", x)]
    assert tache("docker_vps") == tache("docker")
