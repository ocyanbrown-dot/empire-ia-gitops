"""Battements de la tour : ils attendent la fin du passage en cours au lieu d'abandonner.

29/12 : avec « flock -n », les 7 battements de 04:00Z à 06:00Z sont tombés pendant un passage et ont fini en 0 s
(code 75). Le canari de gitleaks, joué par --tags battements, a dépassé 1 h : module 9 descendu de 5 à 2.
"""
import pathlib
import re
import shlex
import subprocess
import time

UNITE = (pathlib.Path(__file__).resolve().parents[1]
         / "roles/ansible_pull_tour/templates/empire-battements-tour.service.j2")


def test_le_battement_attend_le_verrou_du_passage(tmp_path):
    ligne = re.search(r"^ExecStart=/usr/bin/flock (.+?) %h/\.cache/empire-gitops-tour\.lock ",
                      UNITE.read_text(encoding="utf-8"), re.M)
    assert ligne, "le battement ne prend plus le verrou du passage"
    verrou = tmp_path / "verrou"
    passage = subprocess.Popen(["flock", str(verrou), "sh", "-c", "echo pris; sleep 1"], stdout=subprocess.PIPE)
    try:
        assert passage.stdout.readline() == b"pris\n"
        debut = time.monotonic()
        r = subprocess.run(["flock", *shlex.split(ligne.group(1)), str(verrou), "true"], timeout=20)
        assert r.returncode == 0, f"code {r.returncode} : battement sauté parce qu'un passage tournait"
        assert time.monotonic() - debut > 0.5
    finally:
        passage.wait(timeout=20)
