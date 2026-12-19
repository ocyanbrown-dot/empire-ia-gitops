"""PROBATION EN SERVICE (4.5), décision d'Ocyan 19/12 16:05 ET : « on le classe comme terminé parce que le résultat va
venir plus tard ». Toutes les preuves vertes maintenant, fenêtre de remontée R6 pas finie. Rouge sur main : aucun terme
4.5 dans empire:module:niveau, ModuleSousEnService en « < 5 » accepté par charte_v2, et suivi_pieces arrondissait 4.5
à « 4 RÉPOND ». Le calcul lui-même est testé par promtool (outils/tests_prometheus/niveaux.yml)."""
import os
import shutil

from conftest import RACINE


def _regles_rendues(regles, racine):
    _, rendu = regles.rendre_niveaux(racine)
    return [r for g in rendu["groups"] for r in g["rules"]]


def test_niveau_probation_calcule_et_compte_termine(charger):
    regles = charger("ci/regles/regles.py")
    rendues = _regles_rendues(regles, RACINE)
    niveaux = {r["labels"]["numero"]: r["expr"] for r in rendues if r.get("record") == "empire:module:niveau"}
    # LiteLLM (23) et Langfuse (34) ont travail et canari : leur niveau passe par 4.5 sans la fenêtre stable.
    for n in ("23", "34"):
        assert ('(vector(4.5) and on() (empire:preuve:ok{numero="%s",niveau="2"} == 1)' % n) in niveaux[n]
        # Ocyan 19/12 22:26Z : la probation se juge sur la preuve 4.5 (fenêtres courtes de Sloth et canari).
        assert ('(empire:preuve:ok{numero="%s",niveau="4.5"} == 1))' % n) in niveaux[n]
    alerte = [r for r in rendues if r.get("alert") == "ModuleSousEnService"][0]
    assert alerte["expr"].startswith("(empire:module:niveau < 4.5)")
    assert any(r.get("record") == "empire:modules:par_niveau" and r["labels"]["niveau"] == "4.5" for r in rendues)
    assert regles.TESTS["charte_v2"](RACINE) == []


def test_charte_v2_refuse_le_retour_a_moins_de_5(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    for d in ("docs", "roles"):
        shutil.copytree(os.path.join(RACINE, d), tmp_path / d)
    gabarit = tmp_path / "roles/verite/templates/regles_niveaux.yml.j2"
    texte = gabarit.read_text(encoding="utf-8")
    texte = texte.replace("expr: (empire:module:niveau < 4.5)", "expr: (empire:module:niveau < 5)")
    if "expr: (empire:module:niveau < 5)" not in texte:  # main : le seuil était déjà 5, rien à remplacer
        texte = texte.replace("PROBATION", "")
    gabarit.write_text(texte, encoding="utf-8")
    fautes = regles.TESTS["charte_v2"](str(tmp_path))
    assert any("4.5" in f and "ModuleSousEnService" in f for f in fautes)


def test_suivi_pieces_nomme_la_probation(charger):
    suivi = charger("roles/ansible_pull/files/suivi_pieces.py")

    def lire(q):
        if q == "empire:module:niveau":
            return [{"metric": {"numero": "34"}, "value": [0, "4.5"]}, {"metric": {"numero": "23"}, "value": [0, "5"]}]
        return []

    niveau = suivi.niveau_lu(suivi.niveaux_prometheus(lire))
    assert niveau({"numero": 34, "decision": "décidé"}, None)[0] == "4.5 PROBATION EN SERVICE"
    assert niveau({"numero": 23, "decision": "décidé"}, None)[0] == "5 EN SERVICE"
