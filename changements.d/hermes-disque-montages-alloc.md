## 28/12 15:25Z : montages d'allocations Nomad écartés des mesures de disque (FOCUS point 4)

DisqueVaManquer restait en feu 9 fois pour l'allocation 11151ff4 de claude-rc, disparue à 12:15Z : predict_linear sur 6 h
prolonge les séries mortes. Prometheus écarte node_filesystem_* sous /opt/nomad/data/alloc/ (jobs node et nomad-services) :
c'est le disque de la machine, déjà mesuré par « / ». 2 287 séries node_filesystem_avail_bytes de ce type sur la tour.
Test : tests/test_disque_montages_alloc.py. Refs #826.
