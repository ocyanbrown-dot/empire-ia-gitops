"""Module 286 (RedisVL SemanticCache) jusqu'à EN SERVICE : la sonde canari ne pousse vert que si le cache PAR LE SENS se
comporte juste — la question exacte revient du cache avec la bonne réponse, une reformulation serrée est servie la MÊME
réponse SOUS le seuil de distance, et un hors-sujet n'est PAS servi.

Preuve rouge-vert (ci/preuve_rouge_vert.py, [F-16]) : échoue sur main (roles/verite/files/redisvl_canari.py absent) et
passe ici. Vérifie la LOGIQUE métier (verdict_ok) sans redisvl ni Redis : c'est ce qui empêche un store cassé (rien
servi), une mauvaise réponse servie, une reformulation ratée, ou un hors-sujet faussement servi (fausse réponse) de
passer pour un vrai cache par le sens. Le cœur du métier : mots différents + même sens + distance sous le seuil = la même
réponse servie sans appel de modèle."""
import importlib.util

from conftest import RACINE

SCRIPT = RACINE + "/roles/verite/files/redisvl_canari.py"


def _module():
    spec = importlib.util.spec_from_file_location("redisvl_canari", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_vert_si_exact_redite_servies_et_hors_sujet_rejete():
    m = _module()
    # exact servi + bon ; redite servie + bonne réponse + distance 0.05 < 0.25 ; hors-sujet NON servi -> vert
    ok, raison = m.verdict_ok(True, True, True, True, 0.051, False, 0.25)
    assert ok is True, raison


def test_rouge_si_question_exacte_non_servie():
    m = _module()
    ok, _ = m.verdict_ok(False, False, True, True, 0.051, False, 0.25)  # store/index KO : rien ne revient
    assert ok is False


def test_rouge_si_reformulation_non_servie():
    m = _module()
    ok, _ = m.verdict_ok(True, True, False, False, None, False, 0.25)  # pas de HIT par le sens
    assert ok is False


def test_rouge_si_distance_redite_au_dessus_du_seuil():
    m = _module()
    ok, _ = m.verdict_ok(True, True, True, True, 0.262, False, 0.25)  # reformulation trop loin (>= seuil)
    assert ok is False


def test_rouge_si_hors_sujet_faussement_servi():
    m = _module()
    ok, _ = m.verdict_ok(True, True, True, True, 0.051, True, 0.25)  # hors-sujet servi = fausse réponse
    assert ok is False


def test_rouge_si_mauvaise_reponse_servie():
    m = _module()
    ok, _ = m.verdict_ok(True, True, True, False, 0.051, False, 0.25)  # redite servie mais mauvaise réponse
    assert ok is False
