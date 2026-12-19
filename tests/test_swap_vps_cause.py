"""Coordination 19/12 04:46Z : swap du VPS à 86 %, « lire quels processus tiennent le swap et quand il s'est rempli,
cause lue, pas supposée ; ne pas vider à la main ». swap_cause.py n'était joué que sur la tour (root, avec vidage).
Rouge sur main : rien n'écrit etat/swap_vps.txt, et le script dit « SWAP DE LA TOUR » sur toute machine."""
import datetime
import importlib.util

from conftest import RACINE

spec = importlib.util.spec_from_file_location("swap_cause", RACINE + "/roles/atop/files/swap_cause.py")
sc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)


def test_jours_par_defaut_les_trois_derniers():
    j = sc.jours_par_defaut(datetime.date(2026, 12, 19))
    assert j == ["20261217", "20261218", "20261219"]


def test_releve_du_vps_en_lecture_seule_toutes_les_5_min():
    t = open(RACINE + "/roles/eau_top/templates/eau-cause.service.j2", encoding="utf-8").read()
    assert "swap_cause.py --machine {{ inventory_hostname }}" in t
    ligne = [x for x in t.splitlines() if "swap_cause.py --machine" in x][0]
    assert "--appliquer" not in ligne and "etat/swap_{{ inventory_hostname }}.txt" in ligne
    taches = open(RACINE + "/roles/eau_top/tasks/main.yml", encoding="utf-8").read()
    assert "swap_cause.py" in taches
