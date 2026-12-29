"""29/12, slo-ansible-pull rouge : le relevé de place du disque C tournait à chaque passage de la tour et tenait son
verrou de 12 à 15 min (856 à 885 s mesurés sur 4 passages), donc aucun commit n'était appliqué sous 6 min. Le relevé se
fait au plus une fois par 24 h, même quand il n'aboutit pas."""
import datetime as dt
import time

import jinja2
import yaml

from conftest import RACINE


def _taches():
    return yaml.safe_load(open(RACINE + "/roles/portable_windows/tasks/place.yml", encoding="utf-8"))


def _bloc():
    return [t for t in _taches() if "block" in t][0]


def _joue(stat):
    defauts = yaml.safe_load(open(RACINE + "/roles/portable_windows/defaults/main.yml", encoding="utf-8"))
    return jinja2.Environment().compile_expression(_bloc()["when"])(
        now=dt.datetime.now, portable_place_releve={"stat": stat},
        portable_place_age_max_s=defauts["portable_place_age_max_s"])


def test_releve_recent_pas_rejoue():
    assert not _joue({"exists": True, "mtime": time.time() - 3600})


def test_releve_absent_ou_vieux_joue():
    assert _joue({"exists": False})
    assert _joue({"exists": True, "mtime": time.time() - 90000})


def test_age_lu_sur_le_vps_avant_le_releve():
    t = _taches()[0]
    assert t["ansible.builtin.stat"]["path"] == "{{ portable_place_etat }}"
    assert t["delegate_to"] == "vps" and t["register"] == "portable_place_releve"


def test_un_echec_compte_aussi_pour_la_journee():
    """copy ne réécrit pas un contenu identique : sans date, l'âge du fichier ne repartirait pas après un échec."""
    assert "now(" in _bloc()["rescue"][0]["ansible.builtin.copy"]["content"]
