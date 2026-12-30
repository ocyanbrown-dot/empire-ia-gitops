"""Module 278 Scrapling jusqu'à EN SERVICE : la sonde canari ne pousse vert que pour une page RENDUE EN MARKDOWN NON VIDE
AVEC LE BON TITRE.

Preuve rouge-vert (ci/preuve_rouge_vert.py, [F-16]) : échoue sur main (roles/verite/files/scrapling_canari.py absent) et
passe ici. Vérifie la LOGIQUE métier (rendu_ok) sans Scrapling : bon titre + Markdown non vide -> vert ; mauvais titre,
Markdown vide/trop court, ou titre absent -> rouge. C'est ce qui empêche une page vide ou une mauvaise page de passer
pour un vrai rendu."""
import importlib.util

from conftest import RACINE

SCRIPT = RACINE + "/roles/verite/files/scrapling_canari.py"


def _module():
    spec = importlib.util.spec_from_file_location("scrapling_canari", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


MD = "# Example Domain\n\nThis domain is for use in illustrative examples in documents. More information..."


def test_ok_si_bon_titre_et_markdown_non_vide():
    m = _module()
    ok, raison = m.rendu_ok("Example Domain", MD, "Example Domain")
    assert ok is True, raison


def test_rouge_si_titre_inattendu():
    m = _module()
    ok, _ = m.rendu_ok("Autre page", MD, "Example Domain")
    assert ok is False


def test_rouge_si_markdown_vide_ou_court():
    m = _module()
    ok, _ = m.rendu_ok("Example Domain", "   ", "Example Domain")
    assert ok is False
    ok2, _ = m.rendu_ok("Example Domain", "court", "Example Domain")
    assert ok2 is False


def test_rouge_si_titre_absent():
    m = _module()
    ok, _ = m.rendu_ok("", MD, "Example Domain")
    assert ok is False
