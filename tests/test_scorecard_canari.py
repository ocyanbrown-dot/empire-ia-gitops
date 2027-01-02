"""Module 154 (OpenSSF Scorecard) jusqu'à EN SERVICE : la sonde canari ne pousse vert que si Scorecard a vraiment NOTÉ la
posture du dépôt canari peu sûr et l'a SIGNALÉ — note agrégée réelle dans [0, 10], SOUS le seuil, et chaque faille plantée
(Dangerous-Workflow, Pinned-Dependencies, Token-Permissions) vue (note 0).

Preuve rouge-vert (ci/preuve_rouge_vert.py, [F-16]) : échoue sur main (roles/verite/files/scorecard_canari.py absent) et
passe ici. Vérifie la LOGIQUE métier (verdict_ok) sans scorecard : c'est ce qui empêche une sortie vide, une note hors
échelle, un dépôt peu sûr NON signalé (note au-dessus du seuil), ou un moteur qui ne voit plus une faille plantée de
passer pour une vraie notation de chaîne d'approvisionnement."""
import importlib.util

from conftest import RACINE

SCRIPT = RACINE + "/roles/verite/files/scorecard_canari.py"

BON = {"Dangerous-Workflow": 0, "Pinned-Dependencies": 0, "Token-Permissions": 0, "License": 0}


def _module():
    spec = importlib.util.spec_from_file_location("scorecard_canari", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_vert_si_note_sous_seuil_et_failles_vues():
    m = _module()
    # note agrégée 2.3 < 5.0 (dépôt peu sûr signalé) ET chaque faille plantée vue (note 0) -> vert
    ok, raison = m.verdict_ok(2.3, BON, seuil=5.0)
    assert ok is True, raison


def test_rouge_si_note_absente():
    m = _module()
    ok, _ = m.verdict_ok(None, BON, seuil=5.0)  # sortie sans note agrégée : moteur cassé
    assert ok is False


def test_rouge_si_depot_peu_sur_non_signale():
    m = _module()
    ok, _ = m.verdict_ok(7.5, BON, seuil=5.0)  # note au-dessus du seuil : le dépôt peu sûr n'est pas signalé
    assert ok is False


def test_rouge_si_controle_piege_manquant():
    m = _module()
    manquant = {"Pinned-Dependencies": 0, "Token-Permissions": 0, "License": 0}  # Dangerous-Workflow absent
    ok, _ = m.verdict_ok(2.3, manquant, seuil=5.0)
    assert ok is False


def test_rouge_si_faille_plantee_non_vue():
    m = _module()
    rate = dict(BON, **{"Token-Permissions": 10})  # le moteur n'a PAS vu les permissions trop larges
    ok, _ = m.verdict_ok(2.3, rate, seuil=5.0)
    assert ok is False


def test_rouge_si_note_hors_echelle():
    m = _module()
    ok, _ = m.verdict_ok(12.0, BON, seuil=5.0)  # note hors de [0, 10] : sortie incohérente
    assert ok is False
