"""Le relevé du swap (swap_cause.py) relit 3 jours de journaux atop : 14 à 15 s de CPU par passage sur le VPS (journal du
29/12, 10:05Z à 10:25Z). Lancé toutes les 5 min, il ajoutait environ 30 points de CPU du VPS pendant 25 s, 12 fois par
heure, alors que son rapport donne une ligne par demi-heure. Rouge sur main : OnCalendar=*:0/5."""
import os
import re

from conftest import RACINE


def test_releve_du_swap_une_fois_par_heure():
    with open(os.path.join(RACINE, "roles", "eau_top", "templates", "eau-cause.timer.j2"), encoding="utf-8") as f:
        horaires = re.findall(r"^OnCalendar=(.+)$", f.read(), re.M)
    assert len(horaires) == 1, horaires
    assert re.fullmatch(r"\*:[0-5]\d", horaires[0]), "plus d'un relevé par heure : " + horaires[0]
