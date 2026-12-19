"""[F-18] / [F-25] (19/12 22:24 ET) : Nomad a placé Sloth sur le VPS et l'a mis à 39.9 %, au-dessus de son plafond de
30 %. Tout job Nomad est tenu hors du VPS, sauf raison écrite « # vps : ». Rouge sur main : la règle n'existait pas."""
import os
import shutil

from conftest import RACINE


def test_vps_epargne(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["vps_epargne"](RACINE) == []
    copie = tmp_path / "depot"
    shutil.copytree(os.path.join(RACINE, "nomad"), copie / "nomad")
    p = copie / "nomad/jobs/verite-sloth.nomad.hcl"
    p.write_text(p.read_text(encoding="utf-8").replace('value     = "leger"', 'value     = "rien"'), encoding="utf-8")
    assert any("verite-sloth" in f for f in regles.TESTS["vps_epargne"](str(copie)))
