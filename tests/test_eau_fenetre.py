"""Eau : le % de CPU est mesuré sur tout l'intervalle depuis le relevé précédent (environ 2 min), pas sur un échantillon
de 5 s (coordination 18/12 16:03Z, « pointes » du VPS). Constat du 18/12 : une rafale de 30 s (porte-sentinelle toutes les
5 min, canari Prefect toutes les 10 min) tombait dans l'échantillon de 5 s et passait le VPS de 20 % à 70 %. La moyenne
de l'intervalle est la mesure de Prometheus (rate) ; sans relevé précédent récent, l'échantillon de 5 s reste la mesure."""


def _texte(e, occ, tot, vol=0.0):
    idle = tot - occ
    return e.faux_texte(occ - vol, idle, 0.4, vol=vol)


def _mesurer(e, precedents, age):
    # échantillon : 138 -> 148 occupé sur 1230 -> 1240 (rafale : 100 %)
    textes = [_texte(e, 138, 1230), _texte(e, 148, 1240)]
    return e.mesurer({"vps": {"url": "http://v"}}, lire_fn=lambda u: textes.pop(0), dormir=lambda s: None,
                     precedents=precedents, maintenant=lambda: 1000.0 + age)


def test_cpu_sur_intervalle_depuis_releve_precedent(charger):
    e = charger("roles/eau/files/eau_mesure.py")
    m = _mesurer(e, {"vps": {"t": 1000.0, "occ": 100.0, "tot": 1000.0, "vol": 0.0}}, 120)
    # 48 s occupées sur 240 s de CPU depuis le relevé précédent = 20 %, pas les 100 % de la rafale
    assert m["vps"]["cpu_pct"] == 20.0
    assert m["vps"]["fenetre_s"] == 120


def test_sans_releve_precedent_echantillon(charger):
    e = charger("roles/eau/files/eau_mesure.py")
    m = _mesurer(e, {}, 120)
    assert m["vps"]["cpu_pct"] == 100.0
    assert m["vps"]["fenetre_s"] == 5


def test_releve_precedent_trop_vieux_ignore(charger):
    e = charger("roles/eau/files/eau_mesure.py")
    m = _mesurer(e, {"vps": {"t": 1000.0, "occ": 100.0, "tot": 1000.0, "vol": 0.0}}, 900)
    assert m["vps"]["cpu_pct"] == 100.0


def test_compteurs_rendus_pour_le_prochain_releve(charger):
    e = charger("roles/eau/files/eau_mesure.py")
    m = _mesurer(e, {}, 120)
    assert e.compteurs_a_garder(m) == {"vps": {"t": 1120.0, "occ": 148.0, "tot": 1240.0, "vol": 0.0}}
