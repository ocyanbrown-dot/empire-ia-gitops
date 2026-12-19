### Intégration : meta prefect_file posée sur chaque client Nomad (métadonnées dynamiques)

- 19/12 00:52Z, lu : la tour n'a pas meta.prefect_file (rôle nomad joué seulement en root), le job prefect-worker
  l'écartait. Le play « Jobs Nomad » pose prefect_file et prefect_limite de host_vars par nomad node meta apply,
  seulement s'ils diffèrent, avant le plan des jobs.
