"""19/12 05:08Z (etat/garde_derive.txt, Prometheus) : disque de la tour occupé à 92,2 %, DisquePresquePlein en cours,
DisqueVaManquer en attente. Le relevé machine_<machine>.txt ne disait pas qui remplit la racine. Rouge sur main."""
from conftest import RACINE


def test_releve_machine_dit_qui_remplit_le_disque():
    t = open(RACINE + "/roles/eau_top/tasks/main.yml", encoding="utf-8").read()
    assert "docker system df" in t
    assert "du -x --max-depth=1" in t
    assert "/opt/nomad" in t


def test_releve_machine_detaille_le_disque_de_l_utilisateur():
    """Ocyan 19/12 05:33Z : « savoir ce qui n'a pas rapport » sur les deux SSD. Le relevé dit /home 57 Gio sur le VPS
    sans dire où ; il faut 2 niveaux, les gros fichiers et les images Docker. Rouge sur main."""
    t = open(RACINE + "/roles/eau_top/tasks/main.yml", encoding="utf-8").read()
    assert "--max-depth=2" in t and "-size +500M" in t and "docker image ls" in t
