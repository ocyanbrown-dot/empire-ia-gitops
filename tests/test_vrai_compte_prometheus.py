"""etat/vrai_compte.txt recopie les niveaux de Prometheus, il ne les calcule plus (charte v2, [R-22], [R-24]).

Ocyan 19/12 17:44Z : « les mentions en service, il y a personne qui y touche parce que c'est vraiment genre l'état live
du système. À chaque 30 secondes ». Défaut lu le 19/12 17:42Z : vrai_compte.txt (compte_modules.py, charte v1) disait
18 EN SERVICE, Prometheus (empire:module:niveau, règle de 30 s) 14 à 16:56Z : deux chiffres pour la même mesure.
Rouge sur main : compte_modules.py n'a pas de fonction vrai_compte_prometheus et calcule ses propres niveaux.
"""

CHEMIN = "roles/ansible_pull/files/compte_modules.py"


def _lecteur(series):
    def lire(q):
        return series.get(q, [])
    return lire


def _r(metric, valeur, t=1797700000.0):
    return {"metric": metric, "value": [t, str(valeur)]}


SERIES = {
    "empire:module:niveau": [
        _r({"numero": "357", "module": "Prometheus"}, 5),
        _r({"numero": "37", "module": "Headscale 0.29.8"}, 4),
        _r({"numero": "9", "module": "gitleaks"}, 1),
    ],
    "empire:module:degrade == 1": [],
    "empire:module:illisible > 0": [_r({"numero": "9"}, 2)],
}


def test_niveaux_lus_dans_prometheus(charger):
    cm = charger(CHEMIN)
    texte = cm.vrai_compte_prometheus(_lecteur(SERIES))
    # Le chiffre vient de Prometheus, avec son heure : 1 EN SERVICE, 1 RÉPOND, 1 DÉCIDÉ.
    assert "1 EN SERVICE" in texte
    assert "1 RÉPOND" in texte
    assert "1 DÉCIDÉ" in texte
    assert "Prometheus" in texte.splitlines()[0]
    assert "« Prometheus : EN SERVICE (" in texte
    assert "« gitleaks : DÉCIDÉ (" in texte
    assert "preuve de INSTALLÉ ILLISIBLE" in texte


def test_prometheus_illisible_rien_d_invente(charger):
    cm = charger(CHEMIN)

    def panne(q):
        raise OSError("connexion refusée")

    texte = cm.vrai_compte_prometheus(panne)
    # Mesure absente = ILLISIBLE, jamais un niveau calculé à côté (charte, règle 3).
    assert "ILLISIBLE" in texte
    assert "EN SERVICE sur" not in texte


def test_releve_n_utilise_plus_le_calcul_maison(charger):
    import inspect
    cm = charger(CHEMIN)
    src = inspect.getsource(cm.releve)
    assert "vrai_compte_prometheus(" in src
    assert "vrai_compte(lire_gatus()" not in src
