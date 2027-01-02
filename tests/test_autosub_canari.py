"""Module 181 auto-subtitle jusqu'à EN SERVICE : la sonde canari ne pousse vert que pour un VRAI sous-titre — la
transcription contient les mots dits (phrase témoin) ET au moins un segment horodaté (start < end).

Preuve rouge-vert (ci/preuve_rouge_vert.py, [F-16]) : échoue sur main (roles/verite/files/autosub_canari.py absent) et
passe ici. Vérifie la LOGIQUE métier (verdict) sans faster-whisper : phrase témoin présente + segment horodaté -> vert ;
phrase absente, transcription vide, ou aucun segment horodaté -> rouge. C'est ce qui empêche un .srt vide, du bruit, ou
une transcription du mauvais contenu de passer pour un vrai sous-titre. La normalisation (minuscule, sans accents,
ponctuation réduite) rend la comparaison robuste à la casse et à la ponctuation de Whisper."""
import importlib.util

from conftest import RACINE

SCRIPT = RACINE + "/roles/verite/files/autosub_canari.py"

# La transcription réelle de la fixture (discours public JFK) rendue par Whisper tiny int8 sur la tour.
TEXTE = "And so my fellow Americans, ask not what your country can do for you, ask what you can do for your country."
PHRASES = ["ask not what your country"]


def _module():
    spec = importlib.util.spec_from_file_location("autosub_canari", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_vert_si_phrase_et_segment_horodate():
    m = _module()
    ok, raison = m.verdict(TEXTE, [(0.0, 11.0)], PHRASES)
    assert ok is True, raison


def test_vert_malgre_casse_et_ponctuation():
    m = _module()
    ok, raison = m.verdict("ASK NOT -- what your COUNTRY!", [(0.0, 2.5)], PHRASES)
    assert ok is True, raison


def test_rouge_si_phrase_absente():
    m = _module()
    ok, _ = m.verdict("the quick brown fox jumps over the lazy dog", [(0.0, 3.0)], PHRASES)
    assert ok is False


def test_rouge_si_transcription_vide():
    m = _module()
    ok, _ = m.verdict("", [(0.0, 11.0)], PHRASES)
    assert ok is False


def test_rouge_si_aucun_segment_horodate():
    m = _module()
    ok, _ = m.verdict(TEXTE, [], PHRASES)
    assert ok is False


def test_rouge_si_segment_sans_duree():
    m = _module()
    ok, _ = m.verdict(TEXTE, [(2.0, 2.0)], PHRASES)  # end non > start : pas un vrai segment
    assert ok is False
