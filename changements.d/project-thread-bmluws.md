### Nomad : preuve de niveau 5 de la fiche 116 (check_restart) (FOCUS point 4, #239)

- Ocyan 19/12 19:05Z : le socle fondateur d'abord. slo/nomad.yaml, objectif nomad-relance : tâches en échec sur tâches
  relancées ou en échec (compteurs client.allocs.failed et client.allocs.restart, task_runner.go v2.1.1).
- Canari : job canari-relance, sonde TCP sur un port fermé, check_restart relance la tâche, 2 relances par 6 h.
- Preuves de 116 lues dans Nomad (job_summary) au lieu d'une sonde Gatus qui n'existait pas.
  tests/test_preuves_nomad.py::test_116_travail_sloth_et_canari_relance (rouge sur main).
