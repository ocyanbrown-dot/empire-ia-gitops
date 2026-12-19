"""Le compteur maison compte_modules.py est retiré : les niveaux vivent dans Prometheus seulement (charte v2, [R-22]).

Ocyan 19/12 17:44Z : « les mentions en service, il y a personne qui y touche parce que c'est vraiment genre l'état live
du système. À chaque 30 secondes ». 17:47Z : « tout ce qui est module maison, on est censé le remplacer par son module
officiel le plus qualitatif, puis ensuite de le supprimer. Donc, je pense qu'on peut le supprimer ».
Défaut lu le 19/12 17:42Z : etat/vrai_compte.txt (compte_modules.py) disait 18 EN SERVICE, Prometheus
(empire:module:niveau, règle de 30 s) 14 à 16:56Z : deux chiffres pour la même mesure.
Rouge sur main : compte_modules.py existe et calcule ses niveaux ; suivi_pieces.py importe son niveau().
"""
import os

from conftest import RACINE

SUIVI = "roles/ansible_pull/files/suivi_pieces.py"


def _r(metric, valeur):
    return {"metric": metric, "value": [1797700000.0, str(valeur)]}


def test_compteur_maison_retire():
    assert not os.path.exists(os.path.join(RACINE, "roles/ansible_pull/files/compte_modules.py"))


def test_aucun_role_ne_deploie_ni_ne_lance_le_compteur():
    taches = open(os.path.join(RACINE, "roles/ansible_pull/tasks/main.yml"), encoding="utf-8").read()
    defauts = open(os.path.join(RACINE, "roles/ansible_pull/defaults/main.yml"), encoding="utf-8").read()
    assert "src: compte_modules.py" not in taches
    assert 'gitops_compte: "/home/{{ utilisateur }}/.local/libexec/empire-ia/suivi_pieces.py"' in defauts
    # Les fichiers figés de l'ancien compteur sont effacés sur la machine.
    bloc = taches.split("Compteur maison retiré")[1].split("- name:")[0]
    for f in ("vrai_compte.txt", "compte_modules.txt", "compte_modules.py"):
        assert f in bloc


def test_suivi_lit_le_niveau_dans_prometheus(charger):
    suivi = charger(SUIVI)
    series = {"empire:module:niveau": [_r({"numero": "357"}, 5), _r({"numero": "37"}, 4)],
              "empire:module:degrade == 1": [_r({"numero": "37"}, 1)]}
    f = suivi.niveau_lu(suivi.niveaux_prometheus(lambda q: series.get(q, [])))
    assert f({"numero": 357, "decision": "décidé"}, {})[0] == "5 EN SERVICE"
    assert f({"numero": 37, "decision": "décidé"}, {})[0] == "DÉGRADÉ"
    # Absent de Prometheus : ILLISIBLE, jamais un niveau calculé à côté (charte, règle 3).
    assert "ILLISIBLE" in f({"numero": 9, "decision": "décidé"}, {})[1]


def test_prometheus_en_panne_aucun_niveau_invente(charger):
    suivi = charger(SUIVI)

    def panne(q):
        raise OSError("connexion refusée")

    assert suivi.niveaux_prometheus(panne) == {}
