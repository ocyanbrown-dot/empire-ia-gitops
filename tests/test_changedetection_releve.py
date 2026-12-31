"""Module 338 changedetection.io jusqu'à EN SERVICE : la sonde de travail ne pousse vert que si les 4 pages suivies
ont été relues depuis moins de 7 h ET sans erreur.

Preuve rouge-vert (ci/preuve_rouge_vert.py, [F-16]) : échoue sur main (roles/verite/files/changedetection_releve.py
absent) et passe ici. Vérifie la LOGIQUE de jugement (verdict) sans réseau ni conteneur : 4/4 fraîches et sans erreur
-> vert ; une page en erreur, une relecture trop vieille, ou une page absente du relevé -> rouge avec la raison. C'est
ce qui empêche une page jamais relue ou en erreur de passer pour surveillée."""
import importlib.util

from conftest import RACINE

SCRIPT = RACINE + "/roles/verite/files/changedetection_releve.py"
MAINTENANT = 1_700_000_000
FENETRE = 25_200  # 7 h


def _module():
    spec = importlib.util.spec_from_file_location("changedetection_releve", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _etats_ok(m, age=100):
    return {u: {"last_checked": MAINTENANT - age, "last_error": False} for u in m.CIBLES}


def test_vert_si_4_fraiches_sans_erreur():
    m = _module()
    ok, raison = m.verdict(_etats_ok(m), m.CIBLES, MAINTENANT, FENETRE)
    assert ok is True, raison


def test_rouge_si_une_page_en_erreur():
    m = _module()
    etats = _etats_ok(m)
    etats[m.CIBLES[0]]["last_error"] = "Connection timed out"
    ok, raison = m.verdict(etats, m.CIBLES, MAINTENANT, FENETRE)
    assert ok is False and "erreur" in raison


def test_rouge_si_relecture_trop_vieille():
    m = _module()
    etats = _etats_ok(m, age=FENETRE + 3600)  # relue il y a plus de 7 h
    ok, raison = m.verdict(etats, m.CIBLES, MAINTENANT, FENETRE)
    assert ok is False and "ancienne" in raison


def test_rouge_si_jamais_relue():
    m = _module()
    etats = _etats_ok(m)
    etats[m.CIBLES[1]]["last_checked"] = 0  # jamais relue
    ok, raison = m.verdict(etats, m.CIBLES, MAINTENANT, FENETRE)
    assert ok is False and "ancienne" in raison


def test_rouge_si_page_absente_du_releve():
    m = _module()
    etats = _etats_ok(m)
    del etats[m.CIBLES[2]]
    ok, raison = m.verdict(etats, m.CIBLES, MAINTENANT, FENETRE)
    assert ok is False and "absent" in raison
