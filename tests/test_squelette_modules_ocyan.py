"""Ocyan 19/12 07:35Z (« Ben oui, on les ajoute au registre. Je dis oui à tout ») : les 4 gagnants du squelette
(cache par le sens de LiteLLM avec RedisVL, BERTopic, DSPy avec GEPA, DeepEval) sont décidés, chacun avec sa fiche, sa
comparaison au marché ([R-25]) et sa carte des fonctionnalités ([R-17]). Et le cache exact du proxy sert aussi les
longs échanges : LiteLLM v1.114.0 ne met en cache aucune requête de plus de 4 messages (cache_params.max_messages,
défaut 4, litellm/caching/caching.py), donc presque aucun tour d'agent. Rouge sur main."""
import json
import os

import yaml

from conftest import RACINE

MOTS = "Ocyan 19/12 07:35Z"
DECIDES = {52: "litellm_cache_semantique", 286: "litellm_cache_semantique", 261: "dspy_gepa", 288: "dspy_gepa",
           531: "deepeval", 584: "bertopic"}


def fiches():
    return {m["numero"]: m for m in json.load(open(os.path.join(RACINE, "docs/SLO_MODULES.json"),
                                                    encoding="utf-8"))["modules"]}


def test_quatre_gagnants_decides_par_ocyan_avec_comparaison():
    f = fiches()
    for n in DECIDES:
        m = f.get(n)
        assert m and m["decision"] == "décidé", n
        assert MOTS in str(m.get("decide_par", "")), n
        c = m.get("comparaison_marche") or {}
        assert c.get("categorie") and c.get("raison") and len(c.get("concurrents", [])) >= 2, n
        for champ in ("raison_d_etre", "mission", "question_live", "objectif", "verificateur", "sli_requete"):
            assert "à définir" not in str(m.get(champ, "à définir")), (n, champ)


def test_bertopic_au_registre():
    assert "BERTopic" in fiches()[584]["module"]
    assert "| 584 | BERTopic" in open(os.path.join(RACINE, "docs/REGISTRE_MODULES.md"), encoding="utf-8").read()


def test_cartes_des_fonctionnalites():
    for carte in set(DECIDES.values()):
        t = open(os.path.join(RACINE, "docs/fonctionnalites/%s.md" % carte), encoding="utf-8").read()
        assert "## Fonctionnalités" in t and "## Meilleur de sa catégorie" in t, carte


def test_cache_exact_sert_les_longs_echanges():
    t = open(os.path.join(RACINE, "roles/passage_litellm/templates/config.yaml.j2"), encoding="utf-8").read()
    rendu = yaml.safe_load(t.replace("{{ passage_litellm_cache_ttl }}", "3600").replace("{{", "'{{").replace("}}", "}}'"))
    params = rendu["litellm_settings"]["cache_params"]
    assert "max_messages" in params and params["max_messages"] is None
