### Canari de check_restart toutes les 30 min au lieu de 6 h (FOCUS point 4, #820)

- La preuve de travail du module 116 lit une fenêtre de 1 h, mais le canari ne relançait sa tâche que toutes les 6 h. La
  mesure disparaissait entre deux passages, et son retour déclenchait ModuleDescend (5 vers 4.5) sans aucune panne.
- Le défaut général du calcul (#820) reste ouvert pour les autres modules.
  Test : tests/test_canari_relance_cadence.py.
