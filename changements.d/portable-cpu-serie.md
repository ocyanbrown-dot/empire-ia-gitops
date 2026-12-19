### Intégration : chiffres réels en direct du CPU, de la mémoire, du swap et du disque des 3 machines ([F-26])

- Cause lue (19/12 23:17 ET) : le portable envoie windows_cpu_time_seconds_total (windows_exporter 0.32.1), la règle
  lisait windows_cpu_time_total ; la mesure du portable revient dans Prometheus.
- Ocyan 23:12 ET : mémoire, swap et disque de chaque machine en règles Prometheus, lus dans etat/garde_derive.txt ;
  alertes vers ntfy : mémoire ou swap au-dessus de 90 %, disque sous 10 % libre, disque plein dans moins de 24 h.
