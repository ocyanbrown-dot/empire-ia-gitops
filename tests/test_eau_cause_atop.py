"""Eau (coordination 18/12 21:41Z) : sur le VPS, 12,5 % de la capacité ne sont le travail d'aucune unité (relevé 16:40
ET), dont 2,5 % de steal et 1,2 % d'interruptions : environ 9 % sans cause. Le plus gros bloc de la charge du VPS n'a pas
de nom, donc rien ne peut être déplacé ou réparé à bon escient.

Rouge sur main : eau_cause ne lit que la comptabilité de systemd ; les fils du noyau (kswapd, kworker...) et les
processus hors unité n'ont pas de nom.
Vert sur la tête : eau_cause lit la même fenêtre dans le journal d'atop (Atoptool/atop, atop -r -P PRC, photo par
minute, rôle atop) et écrit les processus les plus lourds, avec les fils du noyau marqués et leur total.
"""

PRC = """RESET
PRC vps 1766093400 2026/12/18 16:30:00 60 31 (kswapd0) S 100 900 300 0 120 0 0 1 0 31 y
PRC vps 1766093400 2026/12/18 16:30:00 60 2201 (python3) S 100 400 200 0 120 0 0 0 0 2201 y
PRC vps 1766093400 2026/12/18 16:30:00 60 2202 (python3) S 100 100 0 0 120 0 0 0 0 2201 n
PRC vps 1766093400 2026/12/18 16:30:00 60 88 (kworker/u4:2-events_unbound) I 100 0 500 0 120 0 0 0 0 88 y
SEP
PRC vps 1766093460 2026/12/18 16:31:00 60 31 (kswapd0) S 100 0 600 0 120 0 0 1 0 31 y
PRC vps 1766093460 2026/12/18 16:31:00 60 77 (hermes) S 100 300 0 0 120 0 0 0 0 77 y
"""


def test_atop_nomme_les_processus_et_le_noyau(charger):
    eau = charger("roles/eau_top/files/eau_cause.py")
    p = eau.lire_atop_prc(PRC)
    # kswapd0 : (900+300+0+600)/100 = 18 s ; python3 : processus seulement (6 s), pas le fil ; kworker regroupé
    assert p[0]["nom"] == "kswapd0" and p[0]["cpu_s"] == 18.0 and p[0]["noyau"] is True
    noms = {x["nom"]: x for x in p}
    assert noms["python3"]["cpu_s"] == 6.0 and noms["python3"]["noyau"] is False
    assert noms["kworker/*"]["cpu_s"] == 5.0 and noms["kworker/*"]["noyau"] is True
    assert noms["hermes"]["cpu_s"] == 3.0


def test_texte_ecrit_les_processus_atop(charger):
    eau = charger("roles/eau_top/files/eau_cause.py")
    r = {"duree_s": 1800, "coeurs": 2, "total_pct": 33.9, "hors_unites_pct": 12.5, "groupes": [],
         "atop": {"processus": eau.lire_atop_prc(PRC), "capacite_s": 3600.0}}
    t = eau.texte("vps", "18/12 16:40", r, 30)
    assert "atop" in t and "kswapd0" in t and "(noyau)" in t
    assert "fils du noyau : 0.6 %" in t  # (18 + 5) s sur 3600 s
    assert t.index("kswapd0") < t.index("python3")
