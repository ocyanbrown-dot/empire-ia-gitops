"""Eau, nouveaux plafonds d'Ocyan (18/12 14:23 ET) : « la charge du CPU du VPS doit rester en bas de 30. La charge du
CPU de la tour peut monter à 85. Puis la charge du CPU du PC portable peut également monter à 85. » Ils remplacent le
VPS sous 25 % et l'écart de moins de 30 points entre machines.

Rouge sur main : le VPS à 28 % y est jugé NON (plafond 25) et la tour à 80 % rend l'eau rouge (écart > 30 points).
Vert sur la tête : VPS sous 30, tour et portable jusqu'à 85 ; au-delà, la machine fautive est nommée."""
import os

from conftest import RACINE

MESURE = "roles/eau/files/eau_mesure.py"


def test_vps_sous_30_est_vert(charger):
    eau = charger(MESURE)
    vps_ok, raison, _, _, _ = eau.juger({"vps": {"cpu_pct": 28.0}, "tour": {"cpu_pct": 20.0}}, {})
    assert vps_ok, raison
    assert "plafond 55 %" in raison  # VPS relevé de 30 à 55 % le 19/12 16:37Z ([F-18])
    assert not eau.juger({"vps": {"cpu_pct": 55.0}, "tour": {"cpu_pct": 20.0}}, {})[0]


def test_tour_et_portable_jusqu_a_85(charger):
    eau = charger(MESURE)
    _, _, ok, raison, _ = eau.juger(
        {"vps": {"cpu_pct": 28.0}, "tour": {"cpu_pct": 80.0}, "portable": {"cpu_pct": 85.0}}, {})
    assert ok, raison
    _, _, ok, raison, _ = eau.juger(
        {"vps": {"cpu_pct": 10.0}, "tour": {"cpu_pct": 86.0}, "portable": {"cpu_pct": 5.0}}, {})
    assert not ok
    assert "tour 86.0 % (plafond 85 %)" in raison


def test_plafonds_lus_dans_la_conf(charger):
    eau = charger(MESURE)
    conf = {"plafonds_pct": {"vps": 30, "tour": 50, "portable": 85}}
    assert not eau.juger({"vps": {"cpu_pct": 10.0}, "tour": {"cpu_pct": 60.0}}, conf)[2]


def test_texte_dit_les_plafonds(charger):
    eau = charger(MESURE)
    m = {"vps": {"cpu_pct": 28.0, "coeurs": 2, "charge_pct": 10.0}, "tour": {"cpu_pct": 70.0, "coeurs": 4, "charge_pct": 50.0}}
    t = eau.texte_lisible("x", m, eau.juger(m, {}), [])
    assert "VPS sous 55 %   : OUI" in t
    assert "Plafonds        : OK" in t


def test_conf_du_role_porte_les_plafonds():
    with open(os.path.join(RACINE, "roles/eau/defaults/main.yml"), encoding="utf-8") as f:
        import yaml
        d = yaml.safe_load(f)
    assert d["eau_plafonds_pct"] == {"vps": 55, "tour": 85, "portable": 85, "portables_ubuntu": 90}  # [F-18]
    with open(os.path.join(RACINE, "roles/eau/templates/eau.json.j2"), encoding="utf-8") as f:
        assert "eau_plafonds_pct" in f.read()


def test_regle_plafonds_eau(charger):
    regles = charger("ci/regles/regles.py")
    assert "plafonds_eau" in regles.TESTS
    assert regles.TESTS["plafonds_eau"](RACINE) == []
