"""[R-20] CAPA, 19/12 15:40Z (lu dans etat/nomad_lecture.txt) : le job Nomad netdata tourne en Docker sur le VPS
depuis 14:28Z (allocation 8b3606c1, déploiement sain), et cAdvisor mesure encore /system.slice/netdata.service à
0,023 cœur en moyenne de 15:10Z à 15:40Z : l'ancienne unité tourne à côté du conteneur. Le rôle netdata n'attend que
2 min (20 essais de 6 s) que le conteneur réponde, puis relance l'unité « au passage suivant » ; or le passage root
ne rejoue un rôle inchangé qu'au passage complet, toutes les 6 h (gitops_racine_plein_toutes_s). Le premier
démarrage d'un conteneur sur le VPS bridé (image tirée) peut dépasser 2 min.
Classe : une bascule d'unité vers un job Nomad décidée sur une attente plus courte que le premier démarrage du
conteneur. Garde de classe : bascule_attente de ci/regles/regles.py, sur tous les rôles (netdata, falco, node_exporter).
Rouge sur main : la garde n'existe pas, netdata, falco et node_exporter attendent 120 s."""
import importlib.util
import os

from conftest import RACINE


def _regles():
    spec = importlib.util.spec_from_file_location("regles", os.path.join(RACINE, "ci", "regles", "regles.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_aucune_bascule_ne_decide_sur_une_attente_courte():
    assert _regles().TESTS["bascule_attente"](RACINE) == []


def test_la_garde_voit_les_deux_bascules():
    """La garde lit bien les deux rôles qui basculent une unité vers un job Nomad (sinon elle passerait à vide)."""
    vues = _regles().bascules_vues(RACINE)
    assert {"netdata", "falco", "node_exporter"} <= vues


def test_garde_inscrite_dans_capa():
    capa = open(os.path.join(RACINE, "docs", "CAPA.md"), encoding="utf-8").read()
    assert "| bascule_attente |" in capa
