"""Ocyan 19/12 07:14Z « Pourquoi le Langfuse voit aucun appel? ». Cause lue : le Langfuse de la tour est en v4 (file
v4_legacy_api_usage dans etat/diag_langfuse_tour.txt, mode events_only par défaut). En v4, GET /api/public/observations
répond 404 et plus rien n'est écrit dans l'ancienne table ClickHouse « observations » (guide officiel « upgrade v3 to v4 »).
Les trois compteurs du squelette lisaient ces deux voies mortes : 0 appel vu, toujours. Ils lisent maintenant
l'API officielle Observations v2 (/api/public/v2/observations, pagination par meta.cursor). Rouge sur main."""
import importlib.util
import json
import sys

from conftest import RACINE


def charger(nom, chemin):
    spec = importlib.util.spec_from_file_location(nom, RACINE + chemin)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sys.path.insert(0, RACINE + "/roles/production_flux/files")
preuve = charger("preuve", "/roles/passage_litellm/files/preuve_passage.py")
rep = charger("appels_repetes", "/roles/production_flux/files/appels_repetes.py")
sq = charger("squelette", "/roles/production_flux/files/squelette.py")


def pages(*lots):
    """Faux lecteur : chaque page rend son lot et le curseur de la suivante (None à la fin)."""
    vus = []

    def lire(url, entetes=None, delai=10):
        vus.append(url)
        i = len(vus) - 1
        return 200, {"data": lots[i], "meta": {"cursor": "c%d" % (i + 1) if i + 1 < len(lots) else None}}
    return lire, vus


def test_preuve_lit_l_api_v2_et_suit_le_curseur(monkeypatch):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk")
    lire, vus = pages([{"name": "litellm-x"}], [], [{"name": "y"}])
    monkeypatch.setattr(preuve, "lire_json", lire)
    obs = preuve.langfuse_generations("http://h:1", "2026-12-19T06:00:00Z")
    assert len(obs) == 2 and len(vus) == 3
    assert all("/api/public/v2/observations?" in u and "type=GENERATION" in u and "toStartTime=" in u for u in vus)
    assert "cursor=c1" in vus[1] and "cursor=c2" in vus[2] and "/api/public/observations?" not in "".join(vus)


def test_compteurs_du_squelette_ne_lisent_plus_l_ancienne_table():
    source = open(RACINE + "/roles/production_flux/files/appels_repetes.py", encoding="utf-8").read()
    source += open(RACINE + "/roles/production_flux/files/squelette.py", encoding="utf-8").read()
    assert "FROM observations" not in source


def test_appels_repetes_groupe_les_generations_v2():
    obs = [{"name": "juge", "providedModelName": "glm", "input": "[1]", "startTime": "2026-12-19T06:00:00.000Z"},
           {"name": "juge", "providedModelName": "glm", "input": "[1]", "startTime": "2026-12-19T06:30:00.000Z"},
           {"name": "juge", "providedModelName": "glm", "input": "[2]", "startTime": "2026-12-19T06:40:00.000Z"}]
    g = rep.grouper(obs)
    assert len(g) == 1 and g[0]["n"] == 2 and g[0]["nom"] == "juge" and g[0]["modele"] == "glm"


def test_generations_v2_pagine_et_dit_la_cause(tmp_path):
    cles = tmp_path / "passage-langfuse.env"
    cles.write_text("LANGFUSE_PUBLIC_KEY=pk\nLANGFUSE_SECRET_KEY=sk\n")
    lire, vus = pages([{"name": "a"}], [{"name": "b"}])
    obs, cause = rep.generations("2026-12-12T00:00:00Z", "2026-12-19T00:00:00Z", "core,basic", lire=lire,
                                 base="http://h:1", chemin_cles=str(cles))
    assert cause is None and [o["name"] for o in obs] == ["a", "b"] and "/api/public/v2/observations?" in vus[0]
    obs, cause = rep.generations("a", "b", "core", lire=lire, base="http://h:1", chemin_cles=str(tmp_path / "absent"))
    assert obs == [] and "clés" in cause


def test_squelette_compte_langfuse_par_jour_et_porte_par_appelant():
    n = sq.generations_par_jour([{"startTime": "2026-12-19T12:00:00.000Z"}, {"startTime": "2026-12-19T13:00:00Z"},
                                 {"startTime": "2026-12-18T12:00:00Z"}])
    assert n["2026-12-19"] == 2 and n["2026-12-18"] == 1
    a = sq.porte_appelants([{"ts": "2026-12-19T01:00:00", "appelant": "sonde"},
                            {"ts": "2026-12-19T02:00:00", "appelant": "sonde"},
                            {"ts": "2026-12-19T03:00:00"}, {"ts": "2026-12-19T04:00:00", "inference": False},
                            {"ts": "2026-12-18T02:00:00", "appelant": "sonde"}], "2026-12-19")
    assert a == {"sonde": 2, "inconnu": 1}
