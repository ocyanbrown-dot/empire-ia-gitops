"""Issue #462 (02/01) : le canari Instaloader finissait en « TimeoutExpired » sans rien dire de la cause.

Deux défauts : la sortie d'Instaloader était jetée quand le délai était dépassé, et la version figée (4.14.1) est plus
vieille que la 4.16, qui répare la lecture anonyme des posts d'un profil (« Fix Profile.get_posts() when not logged
in », notes de version officielles), exactement le chemin de ce canari.
"""
import importlib.util
import os
import re

from conftest import RACINE

_SRC = os.path.join(RACINE, "roles", "verite", "files", "instaloader_canari.py")
_spec = importlib.util.spec_from_file_location("instaloader_canari_delai", _SRC)
ic = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ic)


def test_delai_depasse_garde_la_sortie_d_instaloader(tmp_path, monkeypatch, capsys):
    faux = tmp_path / "instaloader"
    faux.write_text("#!/bin/sh\necho 'HTTP 429 Too Many Requests' >&2\nexec sleep 4\n", encoding="utf-8")
    faux.chmod(0o755)
    monkeypatch.setattr(ic, "DELAI_S", 1, raising=False)
    dossier = tmp_path / "sortie"
    dossier.mkdir()
    ok, raison = ic.telecharge(str(dossier), {}, str(faux), "nasa", "", 1)
    assert not ok
    assert "delai" in raison and "429" in raison, raison
    assert "429 Too Many Requests" in capsys.readouterr().err


def test_version_figee_lit_les_posts_en_anonyme():
    with open(os.path.join(RACINE, "nomad", "jobs", "canari-instaloader.nomad.hcl"), encoding="utf-8") as f:
        m = re.search(r'instaloader_version\s*=\s*"(\d+)\.(\d+)', f.read())
    assert m, "version d'Instaloader introuvable dans le job"
    assert (int(m.group(1)), int(m.group(2))) >= (4, 16)
