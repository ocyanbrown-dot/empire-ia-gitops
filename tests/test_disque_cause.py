"""19/12 05:08Z (etat/garde_derive.txt, Prometheus) : disque de la tour occupé à 92,2 %, DisquePresquePlein en cours,
DisqueVaManquer en attente. Le relevé machine_<machine>.txt ne disait pas qui remplit la racine. Rouge sur main."""
from conftest import RACINE


def test_releve_machine_dit_qui_remplit_le_disque():
    t = open(RACINE + "/roles/eau_top/tasks/main.yml", encoding="utf-8").read()
    assert "docker system df" in t
    assert "du -x --max-depth=1" in t
    assert "/opt/nomad" in t
