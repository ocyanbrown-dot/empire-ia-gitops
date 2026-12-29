### Sonde node-exporter-tour : une lecture légère au lieu d'une 2e collecte complète (FOCUS point 6, #797, #686)

- La sonde Gatus lisait toute la page /metrics de la tour chaque minute, en même temps qu'une collecte de Prometheus sur
  deux. Mesuré sur 2 h le 29/12 : 13 s pour une collecte seule, 22 à 25 s à deux, pour 25 s permis. Les collectes ratées
  rallumaient les alertes GitOps.
- Elle ne demande plus que le collecteur loadavg (filtre officiel collect[] de node_exporter) et vérifie toujours
  node_load1. Les montages Nomad orphelins restent à réparer sur la tour (#797).
  Test : tests/test_sonde_node_exporter_tour_legere.py.
