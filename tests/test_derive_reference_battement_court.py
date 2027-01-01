"""derive-reference (module 48) ne déclare pas morte une référence dont le battement a été effacé par Gatus.

Fausse alerte ReferenceMorte du 01/01/2027 20:45Z, module 158, preuve canari. Le canari conftest-temoin (toutes les 6 h)
a réussi vers 18:42Z ; Gatus a rechargé sa configuration et effacé la mesure après 18:46Z. Avec un pas de 10 min, aucun
point de la fenêtre ne tombait sur ces 4 minutes : la source était dite morte alors que le sélecteur est bon."""
MODULE = "outils/derive_reference.py"
UNITES = {"m": 60, "h": 3600}
# Relevé dans Prometheus de la tour (pas de 30 s) : première et dernière lecture de conftest-temoin, en secondes Unix.
VU_DE, VU_A = 1798828920, 1798829160
RELEVE_FAUTIF = 1798835400         # 20:30Z : premier relevé qui a dit la référence morte
CANARI_SUIVANT = 1798850460        # 00:41Z : départ du canari suivant, 6 h après le précédent


def _secondes(duree):
    return int(duree[:-1]) * UNITES[duree[-1]]


def _points_vus(mod, maintenant):
    """Points de la sous-requête [FENETRE:PAS] qui tombent sur la mesure. Prometheus aligne ces points sur les
    multiples du pas, pas sur l'heure de la requête."""
    fenetre, pas = _secondes(mod.FENETRE), _secondes(mod.PAS)
    debut = ((maintenant - fenetre) // pas + 1) * pas
    return [t for t in range(debut, maintenant + 1, pas) if VU_DE <= t <= VU_A]


def test_battement_efface_apres_4_minutes_reste_vu(charger):
    assert _points_vus(charger(MODULE), RELEVE_FAUTIF)


def test_battement_reste_vu_jusqu_au_canari_suivant(charger):
    # 10 min de marge : le temps que le canari suivant se place, tourne et pousse son battement.
    assert _points_vus(charger(MODULE), CANARI_SUIVANT + 600)


def test_fenetre_publiee_egale_a_la_fenetre_interrogee(charger):
    mod = charger(MODULE)
    assert mod.FENETRE_S == _secondes(mod.FENETRE)
