"""Issue #763 (30/12 00:15Z) : appels-repetes tué faute de mémoire sur le VPS, il gardait l'entrée et la sortie entières.

Mesuré au passage de 00:39Z : environ 2,3 Go (RAM et swap) pour 7 jours de générations Langfuse, alors que le regroupement
ne lit que le nom, le modèle, l'empreinte de l'entrée et ses 160 premiers caractères.
"""
import importlib.util
import os
import tracemalloc

from conftest import RACINE

TAILLE = 200_000
PAGES = 20


def _module():
    spec = importlib.util.spec_from_file_location(
        "appels_repetes_memoire", os.path.join(RACINE, "roles/production_flux/files/appels_repetes.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_la_lecture_ne_garde_pas_les_textes_entiers(monkeypatch):
    m = _module()
    pages = iter(range(PAGES))

    def lire(url, entetes=None, delai=30):
        i = next(pages)
        data = [{"name": "juge", "providedModelName": "m", "input": "%06d" % (i % 2) + "x" * TAILLE, "output": "y" * (TAILLE + i),
                 "modelParameters": {"tools": "z" * TAILLE + str(i)}, "startTime": "2026-12-30T00:00:00Z"}
                for _ in range(5)]
        return 200, {"data": data, "meta": {"cursor": "c%d" % i if i < PAGES - 1 else None}}

    monkeypatch.setattr(m, "lire_json", lire)
    monkeypatch.setattr(m, "cles_langfuse", lambda *a: ("p", "s"))
    tracemalloc.start()
    groupes, cause = m.langfuse()
    pic = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert cause is None
    assert [(g["nom"], g["modele"], g["n"], len(g["extrait"])) for g in groupes] == [("juge", "m", 50, 160)] * 2
    # Trois pages entières au plus ; tout garder en ferait vingt.
    assert pic < 3 * 5 * 3 * TAILLE, "pic de %d octets : les textes entiers restent en mémoire" % pic


def test_meme_regroupement_allege_ou_brut():
    m = _module()
    brut = [{"name": "j", "model": "m", "input": {"b": 1, "a": "é"}}, {"name": "j", "model": "m", "input": {"a": "é", "b": 1}},
            {"name": None, "input": None}, {"name": None, "input": None}, {"name": "j", "model": "m", "input": "autre"}]
    assert m.grouper([m.alleger(o) for o in brut]) == m.grouper(brut)
    assert len(m.grouper(brut)) == 2


def test_squelette_lit_aussi_allege():
    source = open(os.path.join(RACINE, "roles/production_flux/files/squelette.py"), encoding="utf-8").read()
    assert "garder=appels_repetes.alleger" in source


def test_seuls_les_champs_lus_sont_gardes():
    """30/12 01:04Z : modelParameters (définitions d'outils) pesait encore 15 Mo par page de 250 après #916."""
    m = _module()
    leger = m.alleger({"id": "1", "name": "j", "providedModelName": "m", "startTime": "2026-12-30T00:00:00Z", "input": "x",
                       "output": "y", "modelParameters": {"tools": "z"}, "metadata": {"a": 1}})
    assert sorted(leger) == ["empreinte", "extrait", "name", "providedModelName", "startTime"]
