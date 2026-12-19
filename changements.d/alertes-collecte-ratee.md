## 19/12 22:30Z : session Claude, socle alertes : une collecte ratée ne fait plus tomber Gatus, ntfy, Alertmanager (FOCUS point 6)

Issue #614. Constat dans Prometheus de la tour : `up{job="gatus"}` à 0 pendant une collecte de 30 s (19/12 18:33:30Z et
19:55:00Z) ; Gatus (28) et ntfy (74) tombaient de 5 à 1 au même cycle, ModuleDescend partait.

- docs/SLO_MODULES.json, fiches 28, 74 et 358 : preuves 2 à 4 et source du canari lues sur 90 s
  (`max_over_time(up{...}[90s])`, `last_over_time(gatus_results_endpoint_success{name="ntfy"}[90s])`,
  `last_over_time(probe_success{job="canari-ntfy"}[90s])`) au lieu de la mesure de l'instant. Une collecte ratée ne
  change rien ; plus de 90 s sans collecte réussie fait toujours descendre le module (R6).
- outils/tests_prometheus/niveaux.yml : collecte ratée à 95 min = toujours 5, pas de ModuleDescend ; Gatus arrêté
  = 28 et 74 à 1 à 102 min.
- tests/test_alertes_collecte_ratee.py : rouge sur main (preuves instantanées), vert sur la tête.
- docs/erreurs_connues/verite.md : ligne 30.
