"""releve_gatus_ntfy.sh retiré (inventaire maison du 19/12 17h, famille 4, issue #238).

Relevé d'installation du lot 9b5 (16/12) : il a servi une fois à écrire la config de Gatus et de ntfy, qui vit depuis dans
le dépôt (rôle gatus_preuves). Personne ne lit etat/releve_gatus_ntfy.txt ; ntfy (74) et la collecte de Gatus sont
mesurés par Prometheus (EN SERVICE). Rouge sur main : le script existe et le rôle le lance à chaque passage."""
import os

from conftest import RACINE


def test_releve_retire_et_fichier_fige_efface():
    assert not os.path.exists(os.path.join(RACINE, "roles/gatus_preuves/files/releve_gatus_ntfy.sh"))
    taches = open(os.path.join(RACINE, "roles/gatus_preuves/tasks/main.yml"), encoding="utf-8").read()
    assert "cmd: releve_gatus_ntfy.sh" not in taches
    assert "releve_gatus_ntfy.txt" in taches.split("Relevé Gatus et ntfy retiré")[1].split("- name:")[0]
