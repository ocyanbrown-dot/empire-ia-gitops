"""[R-18]/[R-29] : sur les portables serveurs Nomad, le drain au changement d'alimentation (services
empire-nomad-batterie et empire-nomad-secteur) est du socle — il vide le client sans arrêter l'agent, donc le votant
Raft reste. RE_SOCLE de ci/regles/regles.py doit les reconnaître, et la règle hors_nomad_exception passe sur le dépôt
(les deux sont inscrits « socle » dans ci/regles/hors_nomad_exceptions.txt).

Rouge sur main : RE_SOCLE n'a pas encore ces deux unités, donc le socle ne les couvre pas et la barrière refuserait des
services systemd hors Nomad sans exception."""
from conftest import RACINE


def test_drain_secteur_est_du_socle(charger):
    regles = charger("ci/regles/regles.py")
    # RE_SOCLE reconnaît les deux services de drain (rouge sur main : absents du socle).
    assert regles.RE_SOCLE.search("empire-nomad-batterie.service")
    assert regles.RE_SOCLE.search("empire-nomad-secteur.service")
    # La règle hors Nomad passe sur le dépôt : les deux unités sont couvertes par hors_nomad_exceptions.txt.
    assert regles.TESTS["hors_nomad_exception"](RACINE) == []
