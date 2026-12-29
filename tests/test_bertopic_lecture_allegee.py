"""Alertes TueFauteDeMemoire et SloBudgetBertopicGroupes, 29/12 15:31Z : le flux bertopic-groupes gardait en mémoire
chaque génération Langfuse entière (entrée, sortie, métadonnées) et le noyau l'a tué à 3 072 Mo. La lecture ne doit
garder que ce que le flux utilise : le texte à regrouper, le nom et le modèle. Rouge sur main."""
import importlib.util
import pathlib

RACINE = pathlib.Path(__file__).resolve().parent.parent
ENV = {"LANGFUSE_PUBLIC_KEY": "a", "LANGFUSE_SECRET_KEY": "b"}


def charger():
    chemin = RACINE / "roles/prefect_worker/files/bertopic_groupes.py"
    spec = importlib.util.spec_from_file_location("bertopic_groupes_allege", chemin)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def generation(i):
    return {"id": "g%d" % i, "name": "juge", "providedModelName": "claude", "metadata": {"gros": "m" * 1000},
            "input": {"messages": [{"role": "system", "content": "s" * 50000}, {"role": "user", "content": "texte %d" % i}]},
            "output": "o" * 50000}


def test_la_lecture_ne_garde_que_ce_que_le_flux_utilise():
    m = charger()
    obs, cause = m.generations("d", "f", ENV, lambda u, e, t: (200, {"data": [generation(i) for i in range(3)]}), "http://lf")
    assert cause is None
    assert sum(len(repr(o)) for o in obs) < 1000  # environ 300 000 sur main
    assert [m.texte_entree(o) for o in obs] == ["texte 0", "texte 1", "texte 2"]
    assert {(o["name"], o["providedModelName"]) for o in obs} == {("juge", "claude")}


def test_le_texte_garde_est_le_meme_pour_chaque_forme_d_entree():
    m = charger()
    entrees = ["brut", None, [], {"a": 1}, [{"role": "user", "content": [{"type": "text", "text": "liste"}]}],
               [{"role": "assistant", "content": "sans utilisateur"}]]
    data = [{"id": str(i), "input": e} for i, e in enumerate(entrees)]
    obs, _ = m.generations("d", "f", ENV, lambda u, e, t: (200, {"data": data}), "http://lf")
    assert [m.texte_entree(o) for o in obs] == [m.texte_entree(o) for o in data]


def test_le_texte_garde_est_borne_a_ce_que_les_vecteurs_lisent():
    """29/12 16:31Z : après #895, le passage réussi montait encore à 3 081 Mo au regroupement, plafond 3 072. Le texte
    entier restait en mémoire alors que les vecteurs n'en lisent que CARACTERES_MAX. Rouge sur main."""
    m = charger()
    long = "début " + "x" * 200000
    formes = [long, [{"role": "user", "content": long}], {"messages": [{"role": "user", "content": long}]}]
    data = [{"id": str(i), "input": e} for i, e in enumerate(formes)]
    obs, _ = m.generations("d", "f", ENV, lambda u, e, t: (200, {"data": data}), "http://lf")
    textes = [m.texte_entree(o) for o in obs]
    assert [len(t) for t in textes] == [m.CARACTERES_MAX] * 3
    # Même vecteur qu'avec le texte entier : le cache et les groupes ne changent pas.
    assert [m.cle_vecteur(t) for t in textes] == [m.cle_vecteur(m.texte_entree(o)) for o in data]
