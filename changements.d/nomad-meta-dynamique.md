### Intégration : meta prefect_file, une seule source (métadonnées dynamiques de Nomad)

- 19/12 00:52Z, lu : la tour n'a pas meta.prefect_file (config du rôle nomad, joué seulement en root), le job
  prefect-worker l'écartait. Seule source désormais : le play « Jobs Nomad » pose prefect_file et prefect_limite de
  host_vars (tour, vps, portable) par nomad node meta apply, seulement s'ils diffèrent, avant le plan des jobs. Les
  configs des agents (rôles nomad et portable_windows) ne les écrivent plus ; la règle refuse les deux sources.
