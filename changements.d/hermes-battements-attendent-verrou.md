## 29/12 : les battements de la tour attendent la fin du passage (FOCUS point 6)

empire-battements-tour abandonnait (flock -n) dès qu'un passage tenait le verrou : 7 battements de suite sautés le 29/12,
canari de gitleaks périmé, module 9 descendu de 5 à 2. Il attend maintenant jusqu'à 1 h (flock -w 3600).

Test : tests/test_battements_attendent_verrou.py (rouge sur main, vert ici). Refs #873.
