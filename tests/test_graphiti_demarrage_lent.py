"""#1150 (02/01) : graphiti-mcp met jusqu'à 4 min à répondre quand la tour est chargée. Avec grace = 90s, Nomad tuait le
conteneur avant la fin de son démarrage, le déploiement échouait et auto_revert revenait à l'ancienne version, à chaque
passage GitOps. Rouge sur main (90 s), vert avec le correctif."""
import re

from conftest import RACINE

JOB = RACINE + "/nomad/jobs/graphiti.nomad.hcl"
DEMARRAGE_MESURE_S = 240


def _secondes(duree):
    valeur, unite = re.fullmatch(r"(\d+)(s|m)", duree).groups()
    return int(valeur) * (60 if unite == "m" else 1)


def _groupe_mcp():
    texte = open(JOB, encoding="utf-8").read()
    return texte[texte.index('group "mcp" {'):]


def _duree(cle):
    return _secondes(re.search(r'(?m)^\s*%s\s*=\s*"(\w+)"' % cle, _groupe_mcp()).group(1))


def test_le_serveur_a_le_temps_de_demarrer_avant_d_etre_relance():
    assert _duree("grace") > DEMARRAGE_MESURE_S


def test_le_deploiement_attend_plus_longtemps_que_le_delai_de_grace():
    assert _duree("grace") + _duree("min_healthy_time") < _duree("healthy_deadline") < _duree("progress_deadline")
