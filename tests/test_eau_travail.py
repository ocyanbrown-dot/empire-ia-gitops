"""Eau (Ocyan 18/12 14:10Z « Oui aux deux ») : le VPS est jugé sur le travail de nos services, la part prise par
l'hébergeur (steal) est affichée à côté et ne compte pas contre le plafond de 25 %.

Rouge sur main : le VPS à 46 % de CPU dont 23,5 % de steal y est jugé NON (46 > 25).
Vert sur la tête : travail des services 22,5 % < 25 %, donc OUI, et la raison montre les deux chiffres.
"""


def test_vps_juge_sur_le_travail_des_services(charger):
    eau = charger("roles/eau/files/eau_mesure.py")
    vps_ok, raison, ecart_ok, _, ecart = eau.juger(
        {"vps": {"cpu_pct": 46.0, "steal_pct": 23.5}, "tour": {"cpu_pct": 29.0}}, {})
    assert vps_ok, raison
    assert "travail des services du VPS 22.5 %" in raison
    assert "part de l'hébergeur 23.5 %" in raison
    assert ecart_ok and ecart == 6.5
