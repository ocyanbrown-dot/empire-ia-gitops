### Exporteur Prefect : part de CPU réglée sur sa mesure (FOCUS point 3)

- 01/01 20:01Z : Nomad place l'exporteur sur portable4. Ses 100 MHz y valent 0,05 cœur, limite stricte : 67 % des périodes
  bridées, lecture de Prometheus passée de 0,7 s (portable3) à plus de 10 s, une sur douze perdue.
- slo-prefect-exporter : 8,3 % d'erreur sur 1 h pour 1 % permis. Le flux d'événements n'a pas décroché (0 reconnexion).
- Part de 100 à 300 MHz. Contrepartie : 200 MHz réservés de plus, et un redémarrage de l'exporteur à la pose.
- Preuve : tests/test_exporteur_prefect_part_cpu.py, rouge à 100, vert à 300. Retour : remettre 100.
