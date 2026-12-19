"""Fiche 126 (plugin Langfuse officiel de Hermes) : allumé n'est pas EN SERVICE. La preuve du passage lit dans Langfuse
les générations écrites par le plugin dans l'heure (métadonnée « service » = hermes-agent, posée sur chaque observation
par le plugin, README de hermes-official-plugins/langfuse) et pousse la sonde Gatus traces-hermes-langfuse, avec
l'heure de la dernière. squelette.txt dit aussi quels noms remplissent Langfuse. Rouge sur main."""
import importlib.util
import os
import sys

from conftest import RACINE


def charger(nom, chemin):
    spec = importlib.util.spec_from_file_location(nom, RACINE + chemin)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sys.path.insert(0, RACINE + "/roles/production_flux/files")
preuve = charger("preuve", "/roles/passage_litellm/files/preuve_passage.py")
sq = charger("squelette", "/roles/production_flux/files/squelette.py")


def test_generations_du_plugin_hermes_comptees_avec_la_derniere_heure():
    obs = [{"name": "LLM call", "metadata": {"service": "hermes-agent"}, "startTime": "2026-12-19T08:01:00.000Z"},
           {"name": "LLM call", "metadata": '{"service": "hermes-agent"}', "startTime": "2026-12-19T08:20:00.000Z"},
           {"name": "litellm-acompletion", "metadata": {"service": "litellm"}, "startTime": "2026-12-19T08:30:00Z"}]
    assert preuve.hermes(obs) == (2, "2026-12-19T08:20:00.000Z")
    assert preuve.hermes([]) == (0, None)


def test_jugement_hermes():
    assert preuve.juger_hermes(3, 5)[0] is True
    assert preuve.juger_hermes(0, 4)[0] is False
    assert preuve.juger_hermes(0, 0)[0] == "ILLISIBLE"
    assert preuve.juger_hermes(0, None)[0] is False


def test_sonde_gatus_declaree():
    t = open(RACINE + "/roles/passage_litellm/templates/60-passage.yaml.j2", encoding="utf-8").read()
    d = open(RACINE + "/roles/passage_litellm/defaults/main.yml", encoding="utf-8").read()
    s = open(RACINE + "/roles/passage_litellm/templates/passage-preuve.service.j2", encoding="utf-8").read()
    assert "passage_litellm_gatus_hermes" in t and "traces-hermes-langfuse" in d and "--cle-hermes" in s


def test_squelette_dit_qui_remplit_langfuse():
    n = sq.noms_langfuse([{"name": "LLM call", "metadata": {"service": "hermes-agent"}}, {"name": "LLM call"},
                          {"name": "chat glm"}])
    assert n.most_common(1)[0] == ("LLM call", 2)


def test_lecture_langfuse_reessaie_une_coupure_puis_dit_la_page(tmp_path):
    import http.client
    rep = charger("appels_repetes", "/roles/production_flux/files/appels_repetes.py")
    cles = tmp_path / "c.env"
    cles.write_text("LANGFUSE_PUBLIC_KEY=pk\nLANGFUSE_SECRET_KEY=sk\n")
    n = {"i": 0}

    def coupe_une_fois(url, entetes=None, delai=10):
        n["i"] += 1
        if n["i"] == 1:
            raise http.client.RemoteDisconnected("fin")
        return 200, {"data": [{"name": "a"}], "meta": {"cursor": None}}
    obs, cause = rep.generations("a", "b", "core", lire=coupe_une_fois, base="http://h:1", chemin_cles=str(cles))
    assert cause is None and len(obs) == 1

    def coupe_toujours(url, entetes=None, delai=10):
        raise http.client.RemoteDisconnected("fin")
    obs, cause = rep.generations("a", "b", "core", lire=coupe_toujours, base="http://h:1", chemin_cles=str(cles))
    assert obs == [] and "RemoteDisconnected" in cause and "page 1" in cause
