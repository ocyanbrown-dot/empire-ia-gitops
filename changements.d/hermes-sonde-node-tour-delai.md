### Sonde node-exporter-tour à 25 s, sondes de sortie dans le groupe à cause connue (FOCUS point 6, #797, #792)

- node_exporter de la tour, tenu à 100 MHz, dépasse les 10 s par défaut de Gatus alors qu'il répond : la sonde prend les
  25 s que Prometheus a déjà (#717). Elle vérifie toujours le contenu. Les montages Nomad qui s'accumulent restent à
  réparer sur la tour (#797).
- plancher-reels-jour et publication-recente (#792) rejoignent la sous-route des sondes à cause connue : elles restent
  rouges et partent encore à Hermes, mais plus à chaque nouvelle sonde rouge.
  Tests : tests/test_sonde_node_exporter_tour_delai.py, tests/test_sondes_connues_groupe.py.
