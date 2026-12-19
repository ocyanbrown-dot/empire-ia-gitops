### Pièces maison : le CPU de chaque unité systemd lu dans Netdata par Prometheus (remplaçant d'eau_cause.py)

- FOCUS point 5 (zéro maison, jamais retiré sans suite) et point 3 (l'eau). Issue #19.
- Prometheus lit le parent Netdata de la tour (job netdata, une seule cible pour le VPS et la tour) et garde la seule
  série du CPU des services systemd ; la règle unite:cpu:pourcent_capacite la ramène en part de la capacité de la
  machine, comme etat/eau_cause_*.txt. Essai promtool : le cas réel du 19/12 00:55 (2,69 % du VPS) est rendu.
- Services --user : réglage de Netdata demandé à la session Nomad partout (#239). eau_cause.py reste en marche ; il ne
  sera retiré qu'une fois la règle lue en direct pour les deux machines, avec le oui d'Ocyan.
