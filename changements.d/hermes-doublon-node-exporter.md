## 23/12 08:30Z : node_exporter de la tour et du VPS lu une seule fois (FOCUS point 4)

Prometheus lisait ces deux machines par le job node et par la découverte Nomad. La découverte écarte maintenant les
adresses de verite_machines. Test : tests/test_node_exporter_une_collecte.py. Refs #730.
