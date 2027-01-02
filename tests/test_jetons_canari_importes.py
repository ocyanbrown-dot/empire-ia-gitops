"""Issue #462 (02/01) : taches/instaloader_canari_jeton.yml existait, mais site.yml ne l'importait pas.

La variable Nomad du canari n'était donc jamais posée : son gabarit l'attendait sans fin (« Missing: nomad.var.block »),
aucun battement ne partait et slo-instaloader restait sans mesure. Garde de toute la classe : chaque
taches/*_jeton.yml est importé par site.yml.
"""
import glob
import os
import re

from conftest import RACINE


def test_chaque_fichier_de_jeton_est_importe_par_site_yml():
    with open(os.path.join(RACINE, "site.yml"), encoding="utf-8") as f:
        importes = set(re.findall(r"^\s*ansible\.builtin\.import_tasks:\s*(\S+)", f.read(), re.M))
    jetons = {"taches/" + os.path.basename(p) for p in glob.glob(os.path.join(RACINE, "taches", "*_jeton.yml"))}
    assert jetons, "aucun taches/*_jeton.yml trouvé : motif à revoir"
    assert sorted(jetons - importes) == []
