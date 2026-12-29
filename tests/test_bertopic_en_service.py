"""Registre 584 (FOCUS point 2, squelette) : BERTopic jusqu'à PROBATION EN SERVICE.

Défaut (lu le 20/12 01:14Z) : empire:module:niveau{numero="584"} = 1. Les exécutions de bertopic-groupes partaient sur
la file « nomad », prise aussi par les workers de l'EliteBook (Docker et Windows) qui n'ont ni BERTopic ni les clés
Langfuse (4 échecs de suite, 19/12 20:51Z à 23:51Z) ; sur la tour chargée, un lot de 32 textes de 6 000 caractères
dépassait les 120 s d'Ollama. La preuve de travail de la fiche était « à poser ».
"""
import json
import os

import yaml

from conftest import RACINE

FLUX = "roles/prefect_worker/files/bertopic_groupes.py"


def test_file_du_seul_worker_qui_a_bertopic(charger):
    m = charger(FLUX)
    p = m.plan_nomad(m.analyser(["--deployer-nomad", "--pool", "eau"]))
    assert p["file"] == "tour"
    src = open(os.path.join(RACINE, FLUX), encoding="utf-8").read()
    assert "# contrainte : logiciel :" in src


def test_lots_de_vecteurs_tenus_sur_une_tour_chargee(charger):
    m = charger(FLUX)
    assert m.LOT <= 16 and m.CARACTERES_MAX <= 2000 and m.DELAI_LOT_S >= 300
    vus = []

    def poster(url, corps, delai):
        vus.append((len(corps["input"]), max(len(t) for t in corps["input"]), delai))
        return {"data": [{"index": i, "embedding": [1.0]} for i in range(len(corps["input"]))]}

    vecs, cause = m.vecteurs(["x" * 9000 + str(i) for i in range(20)], "http://o", poster=poster)
    assert cause is None and len(vecs) == 20
    assert all(n <= m.LOT and lg <= len(m.PREFIXE) + m.CARACTERES_MAX and d == m.DELAI_LOT_S for n, lg, d in vus)


def test_objectif_sloth_et_preuves_de_la_fiche():
    spec = yaml.safe_load(open(os.path.join(RACINE, "slo/bertopic-groupes.yaml"), encoding="utf-8"))
    slo = spec["slos"][0]
    assert spec["service"] == "bertopic-groupes" and slo["name"] == "bertopic-groupes-regroupe"
    assert 'flow_name="bertopic-groupes"' in slo["sli"]["events"]["total_query"]
    d = json.load(open(os.path.join(RACINE, "docs/SLO_MODULES.json"), encoding="utf-8"))
    f = next(x for x in d["modules"] if x["numero"] == 584)
    assert f["preuve"]["travail"] == {"sloth": [["bertopic-groupes", "bertopic-groupes-regroupe"]]}
    assert f["preuve"]["demarre"] == {"nomad": "prefect-worker", "groupe": "linux"}
    assert not f["sli_requete"].startswith("sonde à poser")
    verite = yaml.safe_load(open(os.path.join(RACINE, "roles/verite/defaults/main.yml"), encoding="utf-8"))
    assert "bertopic-groupes" in verite["verite_slo"]


def test_un_texte_deja_vectorise_n_est_jamais_renvoye_a_ollama(charger, tmp_path):
    """Squelette : le même texte, revu d'une heure à l'autre, ne refait pas l'appel d'embedding (2 min par lot de 16
    sur la tour chargée le 20/12 01:43Z ; plusieurs heures pour les 7 jours, chaque heure)."""
    m = charger(FLUX)
    cache = str(tmp_path / "v.jsonl")
    envoyes = []

    def poster(url, corps, delai):
        envoyes.extend(corps["input"])
        return {"data": [{"index": i, "embedding": [float(len(t))]} for i, t in enumerate(corps["input"])]}

    v1, c1 = m.vecteurs(["a", "b", "a"], "http://o", poster=poster, cache=cache)
    assert c1 is None and len(envoyes) == 2
    v2, c2 = m.vecteurs(["b", "c"], "http://o", poster=poster, cache=cache)
    assert c2 is None and len(envoyes) == 3 and envoyes[-1].endswith("c") and v2[0] == v1[1]
    # fenêtre de 7 jours : « a » sorti, le fichier ne garde que b et c
    assert len(open(cache, encoding="utf-8").read().splitlines()) == 2


def test_cache_garde_les_lots_faits_quand_ollama_coupe(charger, tmp_path):
    m = charger(FLUX)
    cache = str(tmp_path / "v.jsonl")
    n = {"lots": 0}

    def poster(url, corps, delai):
        n["lots"] += 1
        if n["lots"] >= 2:
            raise TimeoutError()
        return {"data": [{"index": i, "embedding": [1.0]} for i in range(len(corps["input"]))]}

    textes = ["t%d" % i for i in range(m.LOT * 2)]
    _, cause = m.vecteurs(textes, "http://o", poster=poster, cache=cache, dormir=lambda s: None)
    assert cause and "TimeoutError" in cause
    assert len(m.lire_cache(cache)) == m.LOT


def test_un_lot_tient_sous_le_delai_de_la_porte_d_embeddings(charger):
    """La porte LiteLLM coupe chaque appareil à 10 s (nomad/jobs/porte-litellm.nomad.hcl) et l'écarte 180 s. Mesuré le
    29/12 (#755), textes de 2 000 caractères : lot de 16 = 12 à 16 s sur l'EliteBook, lot de 8 = 7 à 9 s, lot de 4 = 3 à
    5 s. Avec 16, tous les appareils finissaient écartés et chaque flux échouait au lot 1."""
    m = charger(FLUX)
    assert m.LOT <= 4
    tailles = []

    def poster(url, corps, delai):
        tailles.append(len(corps["input"]))
        return {"data": [{"index": i, "embedding": [1.0]} for i in range(len(corps["input"]))]}

    vecs, cause = m.vecteurs(["t%d" % i for i in range(10)], "http://o", poster=poster)
    assert cause is None and len(vecs) == 10 and max(tailles) <= 4
