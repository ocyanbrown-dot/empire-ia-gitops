"""19/12 23:17 ET : Prometheus reçoit du portable windows_cpu_time_seconds_total (windows_exporter 0.32.1, noms lus dans
etat/garde_derive.txt), mais la règle machine:cpu_travail:pourcent lisait windows_cpu_time_total : aucune mesure du
portable. Ocyan 23:12 ET : « avoir les vrais chiffres live des cpu, mémoire, stockage pour ne pas foncer dans un
mur ». Rouge sur main : ancien nom, ni mémoire, ni swap, ni disque, ni alertes."""
import yaml

from conftest import RACINE


def lire(chemin):
    return open(RACINE + "/" + chemin, encoding="utf-8").read()


def test_cpu_du_portable_sous_le_nom_de_windows_exporter_032():
    regles = lire("roles/verite/templates/regles_verite.yml.j2")
    assert "windows_cpu_time_seconds_total" in regles and "windows_cpu_time_total" not in regles
    assert "windows_cpu_time_total" not in lire("roles/eau/files/eau_mesure.py").split("REQUETES_PROMETHEUS", 1)[1]


def test_memoire_swap_disque_et_alertes():
    regles = lire("roles/verite/templates/regles_verite.yml.j2")
    for r in ("record: machine:memoire:pourcent", "record: machine:swap:pourcent", "record: machine:disque_libre:pourcent",
              "alert: MemoirePresquePleine", "alert: SwapPresquePlein", "alert: DisquePresquePlein",
              "alert: DisqueVaManquer", "predict_linear(node_filesystem_avail_bytes"):
        assert r in regles, r
    objectifs = yaml.safe_load(lire("roles/verite/defaults/main.yml"))["verite_objectifs_derive"]
    requetes = " ".join(o["requete"] for o in objectifs)
    for m in ("vps", "tour", "portable"):
        for s in ("machine:memoire:pourcent", "machine:disque_libre:pourcent"):
            assert '%s{machine="%s"}' % (s, m) in requetes, (s, m)
    # 19/12 (swap plein de la tour, « tu vas réglé ça ») : sur Linux, la gêne se lit dans les pages relues du disque et
    # les processus tués (tests/test_swap_plein.py) ; le portable Windows garde son fichier d'échange.
    assert 'machine:swap:pourcent{machine="portable"}' in requetes
    for m in ("vps", "tour"):
        for s in ("machine:defauts_page_majeurs:par_seconde", "machine:tues_faute_de_memoire:1h"):
            assert '%s{machine="%s"}' % (s, m) in requetes, (s, m)


def test_tests_promtool_nourrissent_le_vrai_nom():
    """19/12 04:30Z : main rouge (Barrières, sloth_prometheus.yml) après la PR 243 : le test promtool de la PR 234
    nourrissait encore windows_cpu_time_total, que la règle ne lit plus ; le portable paraissait sans mesure (1 sur 3)."""
    import glob
    for chemin in glob.glob(RACINE + "/outils/tests_prometheus/*.yml"):
        assert "windows_cpu_time_total{" not in open(chemin, encoding="utf-8").read(), chemin
