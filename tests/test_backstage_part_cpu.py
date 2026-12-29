"""Part CPU de Backstage (issue #838) : à 300 MHz sous cpu_hard_limit, il dépassait les 10 s de Gatus.

Mesuré par Prometheus : à 1000 MHz (22 au 24/12), aucune lecture à 10 s et 15 à 18 % de périodes freinées ;
à 300 MHz (depuis #801), 43 à 53 % de périodes freinées et des lectures à 10 s.
"""
import pathlib
import re

JOB = pathlib.Path(__file__).resolve().parents[1] / "nomad/jobs/backstage.nomad.hcl"


def test_part_cpu_de_backstage_tient_la_sonde():
    texte = JOB.read_text(encoding="utf-8")
    tache = texte[texte.index('task "backstage" {'):]
    assert re.search(r"cpu_hard_limit\s*=\s*true", tache)
    cpu = int(re.search(r"resources \{\s*cpu\s*=\s*(\d+)", tache).group(1))
    assert cpu >= 1000, f"{cpu} MHz : Backstage est freiné et rate les 10 s de Gatus"
