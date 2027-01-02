"""31/12 16:24Z : passage de #1006 en 498 s, dont 92 s de prefect_worker, que ce commit ne touchait pas. Quatre
commentaires du rôle citaient le chemin des fiches : roles_a_jouer.py y voyait une lecture et rejouait le rôle à chaque
fiche changée. Rouge sur main : prefect_worker est choisi, et le minuteur peut partir jusqu'à 1 min en retard."""
import importlib.util
import os
import shutil
import subprocess

from conftest import RACINE

FICHES = "docs/SLO_MODULES.json"


def git(d, *a):
    subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"] + list(a),
                   check=True, capture_output=True)


def test_une_fiche_changee_ne_rejoue_pas_prefect_worker(tmp_path):
    spec = importlib.util.spec_from_file_location("raj", RACINE + "/roles/ansible_pull/files/roles_a_jouer.py")
    raj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(raj)
    d = str(tmp_path)
    for r in ("prefect_worker", "gatus_preuves"):
        shutil.copytree(RACINE + "/roles/" + r, d + "/roles/" + r)
    os.makedirs(d + "/docs")
    for texte in ("{}\n", '{"a": 1}\n'):
        with open(d + "/" + FICHES, "w", encoding="utf-8") as f:
            f.write(texte)
        if not os.path.isdir(d + "/.git"):
            git(d, "init", "-q")
        git(d, "add", "-A")
        git(d, "commit", "-q", "-m", "x")
    choisis = raj.roles_a_jouer(d, "HEAD~1", "", ["prefect_worker", "gatus_preuves"])
    assert "prefect_worker" not in choisis


def test_minuteur_de_la_tour_part_a_l_heure():
    with open(RACINE + "/roles/ansible_pull_tour/templates/empire-gitops-tour.timer.j2", encoding="utf-8") as f:
        assert "AccuracySec=1s" in f.read().splitlines()
