"""Un numéro de fiche = un module (issue #634). Rouge sur main, 20/12 00:20Z : Remotion (18/12) et LVM cache (19/12)
portaient tous deux le 367 ; le catalogue de Backstage (une entité module-<numéro>) n'en gardait qu'un, 586 entités
pour 587 fiches. Garde de la classe : aucun numéro donné deux fois, et une fiche ajoutée prend le numéro suivant."""
import json
import os
from collections import Counter

from conftest import RACINE


def fiches():
    with open(os.path.join(RACINE, "docs/SLO_MODULES.json"), encoding="utf-8") as f:
        return json.load(f)["modules"]


def test_aucun_numero_de_fiche_en_double():
    doublons = {n: [m["module"] for m in fiches() if m["numero"] == n]
                for n, c in Counter(m["numero"] for m in fiches()).items() if c > 1}
    assert doublons == {}


def test_lvm_cache_garde_367_remotion_au_numero_suivant():
    par_nom = {m["module"].split(" ")[0]: m for m in fiches()}
    assert par_nom["LVM"]["numero"] == 367
    assert par_nom["Remotion"]["numero"] == 587
    c = par_nom["Remotion"]["comparaison_marche"]
    assert len(c["concurrents"]) >= 2 and c["categorie"] and c["raison"]
