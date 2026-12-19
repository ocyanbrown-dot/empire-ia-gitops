"""Passage du 19/12 05:56Z en code 2 sur le portable : « uv tool install prefect » doit effacer
C:\\empire-ia\\uv\\outils\\prefect\\Scripts pendant que le worker du job Nomad fait tourner prefect.exe
depuis ce dossier ; Windows refuse (Accès refusé, os error 5). Un dossier par jeu de versions : une
montée de version s'installe à côté, le job Nomad lance le prefect.exe de ce même dossier."""
import re
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]
DEFAUTS = RACINE / "roles/portable_windows/defaults/main.yml"
TACHES = RACINE / "roles/portable_windows/tasks/prefect.yml"
JOB = RACINE / "nomad/jobs/prefect-worker.nomad.hcl"


def _dossier_attendu():
    d = yaml.safe_load(DEFAUTS.read_text(encoding="utf-8"))
    assert "prefect_portable_env" in d, "pas de dossier d'environnement par version pour Prefect"
    gabarit = d["prefect_portable_env"]
    valeurs = {
        "prefect_portable_uv": d["prefect_portable_uv"],
        "prefect_version_portable": d["prefect_version_portable"],
        "paramiko_version_portable": d["paramiko_version_portable"],
    }
    return re.sub(r"\{\{\s*(\w+)\s*\}\}", lambda m: valeurs[m.group(1)], gabarit)


def test_installation_dans_un_dossier_par_version():
    texte = TACHES.read_text(encoding="utf-8")
    assert 'UV_TOOL_DIR: "{{ prefect_portable_env }}\\\\outils"' in texte
    assert 'UV_TOOL_BIN_DIR: "{{ prefect_portable_env }}\\\\bin"' in texte
    assert "prefect_portable_uv }}\\\\outils" not in texte, "un chemin pointe encore sur le dossier partagé"
    dossier = _dossier_attendu()
    for version in ("3.9.8", "5.1.0"):
        assert version in dossier


def test_le_job_nomad_lance_le_prefect_du_meme_dossier():
    dossier = _dossier_attendu().replace("\\", "\\\\")
    hcl = JOB.read_text(encoding="utf-8")
    assert f'command = "{dossier}\\\\bin\\\\prefect.exe"' in hcl
    assert f"{dossier}\\\\bin;" in hcl, "le PATH du worker ne contient pas le dossier de la version"
