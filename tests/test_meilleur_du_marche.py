"""[R-25] [F-28] Ocyan 19/12 07:04Z : « avant d'ajouter quoi que ce soit au registre, il faut s'assurer que ce soit le
meilleur de sa catégorie. » Une fiche nouvelle sans comparaison du marché écrite est refusée. Rouge sur main."""
import importlib.util
import json
import os
import shutil

from conftest import RACINE


def _regles():
    spec = importlib.util.spec_from_file_location("regles", os.path.join(RACINE, "ci/regles/regles.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_depot_actuel_conforme():
    assert _regles().t_meilleur_du_marche(RACINE) == []


def _avec_fiche(tmp_path, fiche):
    r = tmp_path / "r"
    (r / "docs").mkdir(parents=True)
    shutil.copy(os.path.join(RACINE, "docs/RAPPELS.md"), r / "docs/RAPPELS.md")
    d = json.load(open(os.path.join(RACINE, "docs/SLO_MODULES.json"), encoding="utf-8"))
    d["modules"].append(fiche)
    (r / "docs/SLO_MODULES.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return str(r)


def test_fiche_neuve_sans_comparaison_refusee(tmp_path):
    reg = _regles()
    r = _avec_fiche(tmp_path, {"numero": reg.MEILLEUR_DEPUIS + 1, "module": "x"})
    assert any("comparaison_marche" in f for f in reg.t_meilleur_du_marche(r))


def test_fiche_neuve_avec_deux_concurrents_acceptee(tmp_path):
    reg = _regles()
    c = {"categorie": "mesure des conteneurs", "raison": "plus d'étoiles, officiel, maintenu",
         "concurrents": [{"module": "a", "depot": "o/a", "etoiles": "10k", "version": "1.0"},
                         {"module": "b", "depot": "o/b", "etoiles": "2k", "version": "2.1"}]}
    r = _avec_fiche(tmp_path, {"numero": reg.MEILLEUR_DEPUIS + 1, "module": "x", "comparaison_marche": c})
    assert reg.t_meilleur_du_marche(r) == []
