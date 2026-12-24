### Fausse alerte ServiceHorsNomad au premier jour d'un portable (FOCUS point 4, #730)

- Les cibles `job="node-exporter"` n'ont pas d'étiquette `machine` : la règle, qui comparait par `machine`, fondait tous
  les portables en un seul. portable4, mesuré en continu depuis le 24/12 08:10Z, passait pour une machine déjà connue la
  veille, et ses services absents des autres portables (NetworkManager, thermald) sonnaient.
- Effet inverse, corrigé aussi : un service nouveau sur un portable restait muet s'il tournait la veille sur un autre.
- Règle : comparaison par `instance` ; le message donne l'adresse quand `machine` manque. Test promtool :
  outils/tests_prometheus/service_hors_nomad.yml.
