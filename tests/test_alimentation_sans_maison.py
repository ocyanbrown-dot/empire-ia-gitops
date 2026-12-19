"""Pièce maison nomad-alimentation.sh (famille 5 de l'inventaire du 19/12 17h) remplacée par le réglage natif de systemd
déjà posé par le rôle nomad pour la classe « portable » : ConditionACPower=true sur nomad.service et règle udev qui
arrête et relance Nomad au débranchement et au branchement (README, ligne « Secteur seulement »). Les portables Ubuntu
du groupe portables_ubuntu sont de classe « portable ». Rouge sur main : le script maison était encore livré."""
import os

import yaml

from conftest import RACINE

ROLE = RACINE + "/roles/alimentation_portable"


def test_secteur_par_systemd_natif_sans_script_maison():
    assert not os.path.exists(ROLE + "/templates/nomad-alimentation.sh.j2")
    texte = open(ROLE + "/tasks/main.yml", encoding="utf-8").read()
    assert "nomad-alimentation.sh" not in texte and "node meta apply" not in texte and "nomad-alimentation.timer" not in texte
    pieces = open(RACINE + "/ci/regles/pieces_depot.txt", encoding="utf-8").read()
    assert "nomad-alimentation" not in pieces
    nomad = open(RACINE + "/roles/nomad/tasks/main.yml", encoding="utf-8").read()
    assert "ConditionACPower=true" in nomad and 'ATTR{online}=="0", RUN+="/bin/systemctl stop nomad"' in nomad
    gv = yaml.safe_load(open(RACINE + "/group_vars/portables_ubuntu.yml", encoding="utf-8"))
    assert gv["nomad_classe"] == "portable"
