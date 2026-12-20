## 19/12 23:40Z : session Claude, socle alertes : canari de ntfy lu sur 6 min (FOCUS point 6)

Issue #627, régression de #617. Lu dans Prometheus de la tour à 23:22:30Z : ntfy (74) alternait entre RÉPOND (4) et
PROBATION (4.5) sur un cycle de 5 min depuis 22:23Z, canari vert. Le job canari-ntfy est collecté toutes les 5 min ;
la source du canari lue sur 90 s n'existait que 90 s sur 5 min (preuve 5c absente, fenêtre stable jamais remplie).

- docs/SLO_MODULES.json, fiche 74 : source du canari `count(last_over_time(probe_success{job="canari-ntfy"}[6m]))`.
- outils/tests_prometheus/niveaux.yml : canari collecté toutes les 5 min, ntfy à 5 à 95 et 98 min (deux phases du cycle).
- tests/test_alertes_collecte_ratee.py : fenêtre du canari de ntfy plus longue que sa collecte ; rouge sur main, vert
  sur la tête.
- docs/erreurs_connues/verite.md : ligne 30 complétée (fenêtre jamais plus courte que la cadence de collecte).
