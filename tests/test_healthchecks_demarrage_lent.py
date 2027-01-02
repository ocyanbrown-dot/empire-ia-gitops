"""#402 (02/01) : sur la tour chargée, healthchecks n'avait pas fini de démarrer 135 s après son départ (15:24:13Z), puis
le conteneur a été remplacé. Avec grace = 90s, check_restart peut le tuer en plein démarrage, et le canari tombe sur un
veilleur absent. Rouge sur main (90 s), vert avec le correctif."""
import re

from conftest import RACINE

JOB = RACINE + "/nomad/jobs/healthchecks.nomad.hcl"
PAS_ENCORE_DEMARRE_S = 135


def _secondes(duree):
    valeur, unite = re.fullmatch(r"(\d+)(s|m)", duree).groups()
    return int(valeur) * (60 if unite == "m" else 1)


def _duree(cle):
    texte = open(JOB, encoding="utf-8").read()
    return _secondes(re.search(r'(?m)^\s*%s\s*=\s*"(\w+)"' % cle, texte).group(1))


def test_le_veilleur_a_le_temps_de_demarrer_avant_d_etre_relance():
    assert _duree("grace") >= 2 * PAS_ENCORE_DEMARRE_S


def test_le_deploiement_attend_plus_longtemps_que_le_delai_de_grace():
    assert _duree("grace") + _duree("min_healthy_time") < _duree("healthy_deadline") < _duree("progress_deadline")
