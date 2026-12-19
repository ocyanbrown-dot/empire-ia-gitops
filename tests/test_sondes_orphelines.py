"""19/12 00:26 ET (etat/gatus_rouges.txt) : 38 sondes rouges sur 179, dont des sondes dont la pièce est retirée par une
décision écrite au dépôt. Elles comptaient comme pannes. Rouge sur main."""
import yaml

from conftest import RACINE


def test_sondes_des_pieces_retirees_sont_retirees():
    d = yaml.safe_load(open(RACINE + "/roles/gatus_preuves/defaults/main.yml", encoding="utf-8"))
    for nom in ("minuteur-evolution-traits", "etat-autocommit", "l09-phoenix-http"):
        assert nom in d["gatus_sondes_retirees"]
