### Intégration : niveau de l'eau lu dans Prometheus à chaque passage ([F-24])

- etat/garde_derive.txt (niveaux de l'eau et des objectifs, lus dans Prometheus de la tour) datait du 18/12 16:44 ET :
  il n'était écrit que quand le rôle verite rejouait. Le premier play de site.yml le réécrit à chaque passage, depuis
  une seule source (roles/verite/tasks/garde_derive.yml, importé aussi par gatus.yml).
