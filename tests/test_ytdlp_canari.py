"""Module 395 yt-dlp jusqu'à EN SERVICE : la sonde canari ne pousse vert que pour une vidéo RÉSOLUE EN FORMATS
TÉLÉCHARGEABLES avec le BON TITRE et une DURÉE réelle.

Preuve rouge-vert (ci/preuve_rouge_vert.py, [F-16]) : échoue sur main (roles/verite/files/ytdlp_canari.py absent) et
passe ici. Vérifie la LOGIQUE métier (extraction_ok) sans yt-dlp ni réseau, sur le dictionnaire JSON déjà rendu : bon
titre + au moins un format + durée réelle -> vert ; mauvais titre, aucun format, durée nulle, ou titre absent -> rouge.
C'est ce qui empêche une page d'erreur ou un extracteur cassé de passer pour une vraie extraction."""
import importlib.util

from conftest import RACINE

SCRIPT = RACINE + "/roles/verite/files/ytdlp_canari.py"


def _module():
    spec = importlib.util.spec_from_file_location("ytdlp_canari", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


INFOS = {"title": "Big Buck Bunny", "duration": 596.46, "formats": [{"format_id": "1"}, {"format_id": "2"}]}


def test_ok_si_bon_titre_formats_et_duree():
    m = _module()
    ok, raison = m.extraction_ok(INFOS, "Big Buck Bunny")
    assert ok is True, raison


def test_rouge_si_titre_inattendu():
    m = _module()
    ok, _ = m.extraction_ok({**INFOS, "title": "Autre vidéo"}, "Big Buck Bunny")
    assert ok is False


def test_rouge_si_aucun_format():
    m = _module()
    ok, _ = m.extraction_ok({**INFOS, "formats": []}, "Big Buck Bunny")
    assert ok is False


def test_rouge_si_duree_nulle_ou_absente():
    m = _module()
    ok, _ = m.extraction_ok({**INFOS, "duration": 0}, "Big Buck Bunny")
    assert ok is False
    ok2, _ = m.extraction_ok({**INFOS, "duration": None}, "Big Buck Bunny")
    assert ok2 is False


def test_rouge_si_titre_absent():
    m = _module()
    ok, _ = m.extraction_ok({**INFOS, "title": ""}, "Big Buck Bunny")
    assert ok is False


def test_rouge_si_metadonnees_absentes():
    m = _module()
    ok, _ = m.extraction_ok(None, "Big Buck Bunny")
    assert ok is False
