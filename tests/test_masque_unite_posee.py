"""[R-20] CAPA, 19/12 07:44Z (lu dans etat/resume_gitops_racine_vps.txt) : le passage root du VPS échoue sur
« Failed to mask unit: File /etc/systemd/system/falcosidekick.service already exists ». systemd masque une unité en
posant un lien vers /dev/null dans /etc/systemd/system ; une unité dont le fichier y est déjà (posée par notre rôle) ne
peut pas être masquée. Classe : masquer une unité que le même rôle pose dans /etc/systemd/system. Garde de classe :
masque_unite_posee de ci/regles/regles.py, sur tous les rôles.
Rouge sur main : la garde n'existe pas et le rôle falco masque falcosidekick.service."""
import importlib.util
import os

from conftest import RACINE


def _regles():
    spec = importlib.util.spec_from_file_location("regles", os.path.join(RACINE, "ci", "regles", "regles.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_aucun_role_ne_masque_une_unite_qu_il_pose():
    assert _regles().TESTS["masque_unite_posee"](RACINE) == []


def test_garde_inscrite_dans_capa():
    capa = open(os.path.join(RACINE, "docs", "CAPA.md"), encoding="utf-8").read()
    assert "| masque_unite_posee |" in capa
