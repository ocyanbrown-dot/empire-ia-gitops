### Intégration : anciens pools Prefect « tour » et « vps » supprimés s'ils sont vides

- Ocyan 19/12 04:42Z : « oui, supprime les deux ». Pools NOT_READY sans worker depuis le pool unique « eau » (17/12).
- Le rôle prefect_serveur relit chaque pool juste avant (existe, exécutions, workers) et le supprime par l'API
  officielle seulement avec 0 exécution et 0 worker. Preuve : etat/prefect_pools_retires.txt de la tour, et la liste
  des pools de etat/garde_derive.txt.
