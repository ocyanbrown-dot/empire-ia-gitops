"""Langfuse en boucle le 02/01/2027 (issue #793) : la sonde de santé est au niveau du groupe, donc check_restart relance
les sept tâches ensemble, ClickHouse compris. Avec 180 s de grâce, l'allocation était relancée environ toutes les 5 min,
avant la fin du démarrage sur le disque dur chargé de la tour. Détail : docs/erreurs_connues/langfuse_nomad.md."""
import re

from conftest import RACINE

JOB = RACINE + "/nomad/jobs/langfuse.nomad.hcl"
UNITES = {"s": 1, "m": 60, "h": 3600}


def _secondes(job, cle):
    valeurs = re.findall(r'(?m)^\s*%s\s*=\s*"(\d+)([smh])"' % re.escape(cle), job)
    assert len(valeurs) == 1, "%s : une seule valeur attendue, lu %s" % (cle, valeurs)
    nombre, unite = valeurs[0]
    return int(nombre) * UNITES[unite]


def test_le_demarrage_a_le_temps_de_finir():
    job = open(JOB, encoding="utf-8").read()
    grace = _secondes(job, "grace")
    sain = _secondes(job, "healthy_deadline")
    progres = _secondes(job, "progress_deadline")
    assert grace >= 900, "grâce de %d s : l'allocation entière est relancée avant la fin du démarrage" % grace
    # Le déploiement ne doit pas être déclaré raté (puis annulé par auto_revert, donc un démarrage à froid de plus)
    # pendant la grâce.
    assert grace < sain < progres, "il faut grace < healthy_deadline < progress_deadline"
