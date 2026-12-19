"""[F-24] (Ocyan 19/12 00:32Z, « oui go. » 00:37Z) : objectif figé 24 heures, l'eau EN SERVICE = la charge du VPS
répartie, ordre en 3 étapes, PR hors objectif en attente, remarques en liste d'attente. Rouge sur main : ni la règle ni
son test n'existent."""
import os
import shutil

from conftest import RACINE


def test_objectif_du_jour(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["objectif_du_jour"](RACINE) == []
    copie = tmp_path / "depot"
    for d in ("docs", "ci"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    p = copie / "docs/FOCUS.md"
    p.write_text(p.read_text(encoding="utf-8").replace("la charge du VPS répartie", "la charge ailleurs"), encoding="utf-8")
    assert any("la charge du VPS répartie" in f for f in regles.TESTS["objectif_du_jour"](str(copie)))
