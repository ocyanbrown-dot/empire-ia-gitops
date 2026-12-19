"""Charte des niveaux, décision d'Ocyan 19/12 22:26Z (« oui pour la charte. tant que ça ne brise rien »), issue #614.

1. PROBATION EN SERVICE (4.5) se juge sur des fenêtres courtes : aucune alerte page de Sloth en feu (brûlure du budget
   sur 1 h et sur 6 h, méthode multi-fenêtres de Sloth) ; le budget restant sur 30 jours n'est exigé que pour EN
   SERVICE (5). Rouge sur main : aucune preuve 4.5t, la probation lisait le budget sur 30 jours (preuve 5).
2. ILLISIBLE garde le niveau prouvé : une preuve absente (collecte ratée) ne fait plus tomber le module à 1 (Langfuse 34,
   worker Prefect 20 et quota 26 à 19:55:30Z). Rouge sur main : le niveau ne lisait jamais le niveau d'avant.
3. garde_derive.txt.j2 nomme chaque niveau calculé (4.5 compris) sans planter sur un niveau inconnu.
Le calcul lui-même est testé par promtool (outils/tests_prometheus/niveaux.yml)."""
import os
import re

from conftest import RACINE


def _rendues(charger):
    regles = charger("ci/regles/regles.py")
    _, rendu = regles.rendre_niveaux(RACINE)
    return regles, [r for g in rendu["groups"] for r in g["rules"]]


def _preuve(rendues, numero, niveau):
    return [r["expr"] for r in rendues if r.get("record") == "empire:preuve:ok"
            and r["labels"] == {"numero": numero, "niveau": niveau}]


def test_probation_sur_fenetres_courtes(charger):
    regles, rendues = _rendues(charger)
    # Prefect serveur (19) : travail sur l'objectif prefect-flux-finis, budget sur 30 jours épuisé le 19/12.
    court = _preuve(rendues, "19", "4.5t")
    assert len(court) == 1
    assert 'ALERTS{alertstate="firing",sloth_severity="page",sloth_service="prefect"' in court[0]
    assert "slo:sli_error:ratio_rate1h" in court[0]
    assert "period_error_budget_remaining" not in court[0]
    assert "or on() (0 *" in court[0]  # illisible, jamais vrai par défaut (R3)
    # EN SERVICE garde le budget sur 30 jours.
    assert "period_error_budget_remaining" in _preuve(rendues, "19", "5t")[0]
    quatre5 = _preuve(rendues, "19", "4.5")[0]
    assert 'niveau=~"4.5t|5c"' in quatre5 and "== 2" in quatre5
    niveau = [r["expr"] for r in rendues if r.get("record") == "empire:module:niveau" and r["labels"]["numero"] == "19"][0]
    assert '(vector(4.5) and on() (empire:preuve:ok{numero="19",niveau="2"} == 1)' in niveau
    assert '(empire:preuve:ok{numero="19",niveau="4.5"} == 1))' in niveau
    assert 'empire:preuve:stable{numero="19"})' in niveau
    assert regles.TESTS["charte_v2"](RACINE) == []


def test_illisible_garde_le_niveau_prouve(charger):
    _, rendues = _rendues(charger)
    niveaux = {r["labels"]["numero"]: r["expr"] for r in rendues if r.get("record") == "empire:module:niveau"}
    for n in ("20", "26", "34"):
        e = niveaux[n]
        assert 'max(last_over_time(empire:module:niveau{numero="%s"}[10m]))' % n in e
        assert 'absent(empire:preuve:ok{numero="%s",niveau="3"})' % n in e or n == "26"
        assert e.startswith("max(label_replace(") and "vector(1)" in e


def test_garde_derive_nomme_chaque_niveau():
    gabarit = open(os.path.join(RACINE, "roles/verite/templates/garde_derive.txt.j2"), encoding="utf-8").read()
    regles = open(os.path.join(RACINE, "roles/verite/templates/regles_niveaux.yml.j2"), encoding="utf-8").read()
    calcules = re.search(r"for niv in (\[[^\]]*'4\.5'[^\]]*\])", regles).group(1)
    noms = re.search(r"set noms = (\{[^}]*\})", gabarit).group(1)
    for niv in eval(calcules):  # liste littérale du gabarit
        assert "'%s':" % niv in noms
    # Un niveau ou une preuve inconnus s'affichent tels quels, jamais d'erreur « object of type 'dict' has no
    # attribute » qui arrêtait le premier play.
    assert not re.search(r"(noms|etapes)\[", gabarit)
