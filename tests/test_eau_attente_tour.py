"""Eau (coordination 18/12 17:19Z) : la tour montre load1 176 % pour 24 % de CPU. La charge (load) compte aussi les
tâches bloquées en attente du disque (état D) ; le CPU ne les voit pas. Avant de donner plus de travail à la tour, le
relevé de la cause doit dire combien de temps les tâches ont attendu le disque, le processeur et la mémoire (PSI du
noyau, /proc/pressure), le temps iowait, et quels processus étaient bloqués (état D)."""
import os

CAUSE = "roles/eau_top/files/eau_cause.py"

PRESSION_IO = "some avg10=1.00 avg60=2.00 avg300=3.00 total=4000000\nfull avg10=0.50 avg60=1.00 avg300=1.50 total=1500000\n"


def test_lire_pression(charger):
    m = charger(CAUSE)
    assert m.lire_pression(PRESSION_IO) == {"some": 4.0, "full": 1.5}
    # Le fichier cpu n'a pas de ligne full sur les anciens noyaux : rien d'inventé.
    assert m.lire_pression("some avg10=0.00 avg60=0.00 avg300=0.00 total=2000000\n") == {"some": 2.0}


def test_attente_sur_la_fenetre(charger):
    m = charger(CAUSE)
    ancien = {"t": 1000.0, "mono": 100.0, "occupe_s": 0.0, "coeurs": 4, "sys": {}, "user": {},
              "modes": {"iowait": 100.0, "steal": 0.0, "irq": 0.0, "softirq": 0.0},
              "pression": {"io": {"some": 50.0, "full": 20.0}, "cpu": {"some": 10.0}, "memory": {"some": 0.0, "full": 0.0}}}
    neuf = {"t": 2800.0, "occupe_s": 1800.0, "coeurs": 4, "sys": {}, "user": {},
            "modes": {"iowait": 820.0, "steal": 0.0, "irq": 0.0, "softirq": 0.0},
            "pression": {"io": {"some": 950.0, "full": 380.0}, "cpu": {"some": 190.0}, "memory": {"some": 18.0, "full": 9.0}}}
    r = m.calculer(ancien, neuf, [])
    a = r["attente"]
    # iowait : part de la capacité (4 cœurs x 1800 s) où un cœur inoccupé attendait le disque.
    assert a["iowait_pct"] == 10.0
    # PSI : part du temps réel (1800 s) où au moins une tâche (some) ou toutes (full) attendaient.
    assert a["io_some_pct"] == 50.0 and a["io_full_pct"] == 20.0
    assert a["cpu_some_pct"] == 10.0 and a["memory_some_pct"] == 1.0 and a["memory_full_pct"] == 0.5
    # Relevé ancien sans pression : aucune part inventée.
    del ancien["pression"]
    assert "io_some_pct" not in m.calculer(ancien, neuf, [])["attente"]


def test_processus_bloques(charger, tmp_path):
    m = charger(CAUSE)
    for pid, comm, etat in ((11, "clickhouse-serv", "D"), (12, "python3", "S"), (13, "kworker/u8:2", "D"),
                            (14, "dockerd", "R")):
        os.makedirs(tmp_path / str(pid))
        (tmp_path / str(pid) / "stat").write_text("%d (%s) %s 1 2 3\n" % (pid, comm, etat))
    (tmp_path / "loadavg").write_text("7.04 3.10 2.00 3/900 4242\n")
    os.makedirs(tmp_path / "self")
    assert m.bloques(str(tmp_path)) == [(11, "clickhouse-serv"), (13, "kworker/u8:2")]
    assert m.charge(str(tmp_path)) == 7.04


def test_texte_montre_l_attente(charger):
    m = charger(CAUSE)
    r = {"duree_s": 1800, "coeurs": 4, "total_pct": 24.0, "hors_unites_pct": 0.0, "detail_hors": {},
         "systeme_termine_pct": None, "lances": [], "groupes": [],
         "attente": {"iowait_pct": 10.0, "io_some_pct": 50.0, "io_full_pct": 20.0, "cpu_some_pct": 10.0,
                     "memory_some_pct": 1.0, "memory_full_pct": 0.5},
         "charge_load1": 7.04, "bloques": [[11, "clickhouse-serv"], [13, "kworker/u8:2"]]}
    t = m.texte("tour", "18/12 12:20", r, 25)
    assert "attente du disque" in t and "50.0 %" in t
    assert "load1 7.04" in t
    assert "clickhouse-serv" in t and "kworker/u8:2" in t
