## 31/12 10:15 PM ET : part CPU de Prometheus réglée sur une mesure juste (FOCUS point 3)

Refs #836. `TacheNomadAuBoutDeSaPart` était en feu sans arrêt pour `verite-prometheus`, pour deux raisons :

- **La règle mesurait mal.** Elle moyennait une jauge instantanée lue toutes les 30 s, en phase avec les évaluations de
  Prometheus : environ 1 780 MHz, pour 1 070 mesurés par le noyau. Elle lit maintenant le compteur cumulé de Nomad, qui
  donne 1 063 au même moment et 1 475 contre 1 471 la veille.
- **La part était trop petite.** 300 MHz réservés pour 1 076 au plus depuis #1024. Elle passe à 1 300.

La tour avait 2 288 MHz libres ; il en reste environ 1 288. La tâche est recréée à la pose, donc Prometheus redémarre.
Test : `outils/tests_prometheus/part_cpu_nomad.yml`, rouge avec l'ancienne règle, vert avec la nouvelle.
