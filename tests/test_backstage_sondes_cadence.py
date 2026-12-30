"""Un seul échec d'une sonde Backstage ne déclenche pas SondeGatusRouge (issue #711, 30/12 15:58Z). Rouge sur main :
canari et témoin sont lus toutes les 15 min, donc un échec pendant un redémarrage reste affiché 15 min, plus que les
10 min de l'alerte. Vert ici : 5 min, la lecture suivante efface l'échec avant l'alerte."""
import json
import os

import jinja2
import yaml

from conftest import RACINE

DELAI_ALERTE_MIN = 10  # « rouge depuis 10 min », résumé de l'alerte SondeGatusRouge


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def test_sondes_backstage_relues_avant_l_alerte():
    defauts = yaml.safe_load(lire("roles/verite/defaults/main.yml"))
    defauts["verite_fiches"] = json.loads(lire("docs/SLO_MODULES.json"))["modules"]
    rendu = yaml.safe_load(jinja2.Environment(undefined=jinja2.DebugUndefined)
                           .from_string(lire("roles/verite/templates/57-verite.yaml.j2")).render(**defauts))
    sondes = {e["name"]: e["interval"] for e in rendu["endpoints"] if e["group"] == "backstage"}
    assert {"backstage-pret", "backstage-catalogue", "backstage-canari", "backstage-temoin"} <= set(sondes)
    for nom, intervalle in sondes.items():
        assert intervalle.endswith("m") and int(intervalle[:-1]) < DELAI_ALERTE_MIN, (nom, intervalle)
