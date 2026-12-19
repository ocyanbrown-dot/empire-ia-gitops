### Alerte ServiceHorsNomad (FOCUS point 3, [F-27], #239)

- Règle Prometheus `ServiceHorsNomad` (rôle verite) : une unité systemd du système, service ou minuterie, active depuis
  30 min sans l'être la veille, hors du socle, sur une machine mesurée depuis un jour : ticket vers ntfy.
- Test promtool : outils/tests_prometheus/service_hors_nomad.yml (nouveau service, socle, machine neuve).
