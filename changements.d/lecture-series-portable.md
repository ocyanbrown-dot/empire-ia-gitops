### Intégration : séries de CPU reçues du portable lues à chaque passage ([F-26])

- La cible windows du portable est « up » dans Prometheus, mais machine:cpu_travail:pourcent n'a pas de série portable.
  etat/garde_derive.txt liste les séries windows_cpu* reçues, pour lire la cause au lieu de la supposer.
