### Intégration : Nomad lu sur le serveur et sur le portable, worker réel de chaque exécution Prefect ([R-16], [R-18])

- Chaque passage de la tour recopie dans etat/nomad_lecture.txt les nœuds Nomad, le job prefect-worker et l'agent du
  portable (agent-info, tâche planifiée, fin de C:\nomad\nomad.log). Portable injoignable : le passage continue.
- Agent Nomad du portable : journal dans C:\nomad\nomad.log.
- eau.txt : le worker qui a pris chaque exécution est lu dans ses logs Prefect (Prefect 3.9.8 ne pose que le pid).
