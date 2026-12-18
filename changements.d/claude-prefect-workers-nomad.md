### Intégration : workers Prefect en jobs Nomad, sans machine imposée ([R-18] point 3)

- Job nomad/jobs/prefect-worker.nomad.hcl de type system : Nomad pose un worker Prefect sur chaque machine du groupe
  « default » (tour, VPS, portable), file de la machine plus file commun du pool eau, limite lue dans la meta du client.
- Le rôle nomad lance lui-même ce job sur le serveur (nomad job plan -diff, puis nomad job run s'il change).
- Les clients Nomad (Linux et portable) annoncent prefect_file et prefect_limite dans leur meta.
- Les anciens workers (systemd prefect-worker-tour et -vps, tâche EmpireIA-Prefect) restent jusqu'à la preuve.
