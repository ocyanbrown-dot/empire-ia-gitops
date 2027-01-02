#!/usr/bin/env python3
"""Tests red/green de la sonde de travail du module 178 (Instaloader).

N'exercent QUE la logique pure (verdict, choisir_identite, masque) : aucun réseau, aucun Instaloader, aucun OpenBao.
C'est cette logique qui décide vert/rouge ; le sous-processus Instaloader et le POST Gatus sont hors test (comme
test_ytdlp_canari.py)."""
import importlib.util
import os
import pathlib

_SRC = pathlib.Path(__file__).resolve().parent.parent / "roles" / "verite" / "files" / "instaloader_canari.py"
_spec = importlib.util.spec_from_file_location("instaloader_canari", _SRC)
ic = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ic)


def _ecrit(p, octets):
    p.write_bytes(b"x" * octets)


def test_verdict_ok_mp4_et_legende(tmp_path):
    _ecrit(tmp_path / "REEL.mp4", ic.MIN_MP4_OCTETS + 10)
    (tmp_path / "REEL.txt").write_text("legende du reel", encoding="utf-8")
    ok, raison = ic.verdict(str(tmp_path))
    assert ok, raison


def test_verdict_rouge_sans_mp4(tmp_path):
    (tmp_path / "REEL.txt").write_text("legende", encoding="utf-8")
    ok, raison = ic.verdict(str(tmp_path))
    assert not ok and "mp4" in raison.lower()


def test_verdict_rouge_mp4_trop_petit(tmp_path):
    _ecrit(tmp_path / "REEL.mp4", 1024)  # 1 ko < 100 ko
    (tmp_path / "REEL.txt").write_text("legende", encoding="utf-8")
    ok, raison = ic.verdict(str(tmp_path))
    assert not ok and "petit" in raison.lower()


def test_verdict_rouge_sans_legende(tmp_path):
    _ecrit(tmp_path / "REEL.mp4", ic.MIN_MP4_OCTETS + 10)
    ok, raison = ic.verdict(str(tmp_path))
    assert not ok and "legende" in raison.lower()


def test_verdict_rouge_dossier_absent(tmp_path):
    ok, raison = ic.verdict(str(tmp_path / "nexiste-pas"))
    assert not ok and "dossier" in raison.lower()


def test_choisir_identite_login_si_user_et_pass():
    mode, user = ic.choisir_identite({"ig_user": "grace", "ig_pass": "secret"})
    assert mode == "login" and user == "grace"


def test_choisir_identite_anonyme_si_incomplet():
    assert ic.choisir_identite({"ig_user": "grace", "ig_pass": ""})[0] == "anonyme"
    assert ic.choisir_identite({"ig_user": "", "ig_pass": "secret"})[0] == "anonyme"
    assert ic.choisir_identite({})[0] == "anonyme"
    assert ic.choisir_identite(None)[0] == "anonyme"


def test_masque_ne_revele_jamais_la_valeur():
    assert ic.masque("motdepasse") == "presente, 10 car."
    assert ic.masque("") == "(vide)"
    # jamais la valeur en clair
    assert "motdepasse" not in ic.masque("motdepasse")


if __name__ == "__main__":
    import sys
    import tempfile
    echecs = 0
    for nom, fn in sorted(globals().items()):
        if nom.startswith("test_") and callable(fn):
            try:
                if "tmp_path" in fn.__code__.co_varnames[: fn.__code__.co_argcount]:
                    with tempfile.TemporaryDirectory() as d:
                        fn(pathlib.Path(d))
                else:
                    fn()
                print("ok   %s" % nom)
            except AssertionError as e:
                echecs += 1
                print("FAIL %s : %s" % (nom, e))
    sys.exit(1 if echecs else 0)
