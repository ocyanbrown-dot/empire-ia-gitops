"""Module 180 librosa jusqu'à EN SERVICE : la sonde canari ne pousse vert que pour un tempo MESURÉ JUSTE (128 BPM à
2 près) AVEC AU MOINS UN BATTEMENT.

Preuve rouge-vert (ci/preuve_rouge_vert.py, [F-16]) : échoue sur main (roles/verite/files/librosa_canari.py absent) et
passe ici. Vérifie la LOGIQUE métier (tempo_ok) sans librosa : tempo dans la tolérance + battements -> vert ; tempo
hors tolérance, aucun battement, ou tempo absent -> rouge. C'est ce qui empêche une mesure fausse ou un silence de
passer pour un vrai tempo. 128 BPM (et non 120) : librosa 0.11 cale sur une grille log (128 -> 129.20, dans ±2 ;
120 -> 117.45, hors ±2) ; 128 est aussi le tempo court-format canonique."""
import importlib.util

from conftest import RACINE

SCRIPT = RACINE + "/roles/verite/files/librosa_canari.py"


def _module():
    spec = importlib.util.spec_from_file_location("librosa_canari", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_ok_si_tempo_juste_et_battements():
    m = _module()
    ok, raison = m.tempo_ok(129.20, 61, 128.0, 2.0)  # la vraie valeur que librosa rend pour un clip 128 BPM
    assert ok is True, raison


def test_rouge_si_tempo_hors_tolerance():
    m = _module()
    ok, _ = m.tempo_ok(117.45, 57, 128.0, 2.0)  # ce que donnerait une cible 120 (grille log) : hors ±2
    assert ok is False


def test_rouge_si_aucun_battement():
    m = _module()
    ok, _ = m.tempo_ok(128.0, 0, 128.0, 2.0)
    assert ok is False


def test_rouge_si_tempo_absent():
    m = _module()
    ok, _ = m.tempo_ok(None, 61, 128.0, 2.0)
    assert ok is False
