## 29/12 10:15Z : DisqueVaManquer, une alerte par disque au lieu de trois (FOCUS point 4)

Le disque C: du portable sonnait trois fois : windows_exporter, puis /mnt/c et /usr/lib/wsl/drivers, montages 9p de WSL2.
La règle écarte maintenant 9p, nfs et fuse, comme DisquePresquePlein. Le résumé nomme l'instance quand le label machine
manque. Tests : tests/test_disque_partages.py et outils/tests_prometheus/memoire_disque.yml. Refs #885.
