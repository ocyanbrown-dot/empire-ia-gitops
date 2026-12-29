"""DisqueVaManquer : un partage (9p, nfs, fuse) n'est pas un disque de la machine (issue 885).

Le 29/12, le disque C: du portable sonnait trois fois : windows_exporter, puis /mnt/c et /usr/lib/wsl/drivers vus de WSL2.
La règle DisquePresquePlein écartait déjà ces montages.
"""
import pathlib
import re

import pytest

REGLES = pathlib.Path(__file__).resolve().parents[1] / "roles/verite/templates/regles_verite.yml.j2"


def _bloc():
    texte = REGLES.read_text(encoding="utf-8")
    return re.search(r"- alert: DisqueVaManquer\n.*?(?=\n      - )", texte, re.S).group(0)


def _ecartes():
    return re.search(r'fstype!~"([^"]+)"', _bloc()).group(1)


@pytest.mark.parametrize("fstype", ["9p", "nfs", "nfs4", "fuse.sshfs"])
def test_partages_ecartes(fstype):
    assert re.fullmatch(_ecartes(), fstype)


@pytest.mark.parametrize("fstype", ["ext4", "xfs", "btrfs", "vfat"])
def test_vrais_disques_gardes(fstype):
    assert not re.fullmatch(_ecartes(), fstype)


def test_resume_nomme_la_machine_sans_label_machine():
    assert "or $labels.machine $labels.instance" in _bloc()
