"""Eau (Ocyan 18/12 14:25Z : « Mon portable est prêt à avoir de la charge CPU ») : le portable Windows doit être mesuré
avec les deux autres machines, sinon l'eau ne peut pas être prouvée.

Rouge sur main : eau_mesure.py ne lit que node_exporter (Linux) ; le texte de prometheus-community/windows_exporter
donne « node_cpu_seconds_total ou node_load1 absent », et aucune règle ne dit qu'une machine attendue manque.
Vert sur la tête : le texte de windows_exporter est lu (CPU, RAM, fichier d'échange), et l'eau est rouge tant qu'une
machine attendue (vps, tour, portable) n'est pas mesurée.
"""

GIO = 1024.0 ** 3


def texte_windows(occupe, idle, dispo_gio, echange_libre_gio, operations=0, nom_cpu="windows_cpu_time_total"):
    lignes = []
    for c in range(4):
        lignes.append('%s{core="0,%d",mode="idle"} %s' % (nom_cpu, c, idle / 4))
        lignes.append('%s{core="0,%d",mode="user"} %s' % (nom_cpu, c, occupe / 4))
        lignes.append('%s{core="0,%d",mode="privileged"} 0' % (nom_cpu, c))
    lignes.append("windows_memory_physical_total_bytes %s" % (16 * GIO))
    lignes.append("windows_memory_available_bytes %s" % (dispo_gio * GIO))
    lignes.append('windows_pagefile_limit_bytes{file="\\\\??\\\\C:\\\\pagefile.sys"} %s' % (4 * GIO))
    lignes.append('windows_pagefile_free_bytes{file="\\\\??\\\\C:\\\\pagefile.sys"} %s' % (echange_libre_gio * GIO))
    lignes.append("windows_memory_swap_page_operations_total %s" % operations)
    return "\n".join(lignes) + "\n"


def test_portable_windows_mesure(charger):
    eau = charger("roles/eau/files/eau_mesure.py")
    textes = [texte_windows(100, 900, 12, 3), texte_windows(140, 960, 12, 3, operations=50)]
    m = eau.mesurer({"portable": {"url": "http://p"}}, lire_fn=lambda u: textes.pop(0), dormir=lambda s: None)
    p = m["portable"]
    assert "erreur" not in p, p
    assert p["cpu_pct"] == 40.0
    assert p["coeurs"] == 4
    assert p["ram_pct"] == 25.0 and p["ram_gio"] == 16.0
    assert p["swap_pct"] == 25.0 and p["swap_gio"] == 4.0


def test_eau_rouge_si_une_machine_attendue_manque(charger):
    eau = charger("roles/eau/files/eau_mesure.py")
    conf = {"machines_attendues": ["vps", "tour", "portable"]}
    ok, raison = eau.juger_presence({"vps": {"cpu_pct": 30.0}, "tour": {"cpu_pct": 26.0}}, conf)
    assert not ok and "portable" in raison
    ok, raison = eau.juger_presence({"vps": {"cpu_pct": 30.0}, "tour": {"cpu_pct": 26.0},
                                     "portable": {"erreur": "refusé"}}, conf)
    assert not ok and "portable" in raison
    ok, _ = eau.juger_presence({n: {"cpu_pct": 10.0} for n in ("vps", "tour", "portable")}, conf)
    assert ok


def test_portable_windows_exporter_0_32_nom_cpu(charger):
    """windows_exporter 0.32 (la version posée sur le portable) nomme le compteur windows_cpu_time_seconds_total.
    eau.txt 18/12 10:04 ET : « portable ILLISIBLE … node_cpu_seconds_total ou node_load1 absent »."""
    eau = charger("roles/eau/files/eau_mesure.py")
    nom = "windows_cpu_time_seconds_total"
    textes = [texte_windows(100, 900, 12, 3, nom_cpu=nom), texte_windows(140, 960, 12, 3, operations=50, nom_cpu=nom)]
    m = eau.mesurer({"portable": {"url": "http://p"}}, lire_fn=lambda u: textes.pop(0), dormir=lambda s: None)
    p = m["portable"]
    assert "erreur" not in p, p
    assert p["cpu_pct"] == 40.0 and p["coeurs"] == 4
