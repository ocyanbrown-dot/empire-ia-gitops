### Nomad : preuve de niveau 5 de la fiche 228 (Nomad Autoscaler) (FOCUS point 4, #239)

- Ocyan 19/12 19:05Z : le socle fondateur d'abord. Objectif Sloth nomad-autoscaler-reaction : minutes où le canari est
  au bout de sa part de CPU sans 2e copie (mesures des clients et du chef de Nomad, pas de l'autoscaler).
- Canari : job canari-autoscaler (bloc scaling, APM prometheus, target-value 50), 10 min de charge toutes les 6 h tenue
  à 20 MHz par cpu_hard_limit. tests/test_preuves_nomad.py::test_228_travail_sloth_et_canari_de_charge (rouge sur main).
