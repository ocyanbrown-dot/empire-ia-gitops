"""Eau (coordination 18/12 16:03Z) : le VPS dépasse 25 % sur certains relevés de 2 min (64 % à 10:36, 77 % à 10:50 ET)
alors que la fenêtre de 30 min de eau_cause est à 20,4 %. La cause de ces pointes est invisible : eau_cause n'écrit
que la fenêtre de 30 min.

Rouge sur main : pas de lecture des 5 dernières minutes.
Vert sur la tête : quand le travail des services (total moins steal) des 5 dernières minutes dépasse le plafond,
eau_cause écrit une ligne datée avec les groupes d'unités qui l'ont pris (etat/eau_pointes_<machine>.txt).
"""


def releve(t, occupe_s, steal, unites):
    return {"t": t, "mono": t, "occupe_s": occupe_s, "coeurs": 2, "system_slice_s": None,
            "modes": {"steal": steal, "irq": 0, "softirq": 0},
            "sys": {}, "user": {u: (ns, "1") for u, ns in unites.items()}}


def test_pointe_de_5_min_nommee(charger):
    eau = charger("roles/eau_top/files/eau_cause.py")
    a = releve(1000, 0, 0, {"porte-sentinelle.service": 0, "hermes-gateway.service": 0})
    b = releve(1300, 330, 30, {"porte-sentinelle.service": 200 * 10**9, "hermes-gateway.service": 40 * 10**9})
    r = eau.calculer(a, b, [])
    ligne = eau.ligne_pointe(r, "18/12 10:50", 25)
    assert ligne is not None
    assert ligne.startswith("18/12 10:50")
    assert "services 50.0 %" in ligne and "steal 5.0 %" in ligne
    assert ligne.index("porte-sentinelle.service") < ligne.index("hermes-gateway.service")


def test_pas_de_pointe_sous_le_plafond(charger):
    eau = charger("roles/eau_top/files/eau_cause.py")
    a = releve(1000, 0, 0, {"x.service": 0})
    b = releve(1300, 90, 0, {"x.service": 90 * 10**9})
    assert eau.ligne_pointe(eau.calculer(a, b, []), "18/12 10:55", 25) is None
