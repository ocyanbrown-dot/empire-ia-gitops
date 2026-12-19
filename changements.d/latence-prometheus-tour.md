### Latence tour vers VPS lue dans le Prometheus de la tour (FOCUS point 3, [F-27], #239)

- site.yml, tâche « Serveur Nomad lu » : la latence du maillage est demandée au Prometheus de la tour (adresse du
  serveur Nomad, port 9095) et non à 127.0.0.1 du VPS, où rien n'écoute ; curl dit son erreur au lieu de la taire.
  Lu le 19/12 06:45Z dans etat/nomad_lecture.txt : trois requêtes sans réponse.
