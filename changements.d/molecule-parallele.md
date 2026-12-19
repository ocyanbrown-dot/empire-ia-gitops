### Intégration : Molecule en parallèle sur main (issue #219)

- Mesuré 19/12 02:03Z : Molecule 339 s sur 377 s de barrières, en un seul passage « complet » sur main.
- ci/molecule_lots.sh « tous » rend maintenant chaque lot de molecule/default/lots.json à part : main rejoue tous les
  lots, chacun sur son runner, en même temps ; la branche valide attend toujours chacun (même sévérité). Aucun
  changement dans .github/workflows : la matrice existait déjà.
