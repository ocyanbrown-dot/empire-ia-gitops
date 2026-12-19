### Intégration : main de nouveau vert (nom de la série CPU du portable dans un test promtool)

- 19/12 04:30Z : Barrières rouges sur main après la fusion de 243 et 234 : outils/tests_prometheus/sloth_prometheus.yml
  nourrissait windows_cpu_time_total, que la règle ne lit plus depuis 243 (windows_exporter 0.32.1 expose
  windows_cpu_time_seconds_total). Le test promtool prend le vrai nom ; un test pytest refuse l'ancien nom.
