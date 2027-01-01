### slo/ansible-pull : une collecte ratée de la tour ne fait plus descendre le module 16 (FOCUS point 4)

- 01/01 11:13:50Z : la collecte node_exporter de la tour a expiré (25 s), la tour montait en charge. L'objectif a compté
  la mesure absente comme une minute hors synchro : 1,7 % d'erreur sur 1 h pour 1 % permis, module 16 de 5 à 4.5. La
  synchro avait pourtant moins de 90 s avant et après.
- `last_over_time(...[5m])` relit la dernière heure de synchro. Son âge continue de grandir : le seuil de 360 s reste
  aussi strict, et plus de 5 min sans mesure reste une erreur. Refs #686.
- Preuve : outils/tests_prometheus/sloth_ansible_pull.yml, deux cas ajoutés (collecte ratée, mesure disparue).
