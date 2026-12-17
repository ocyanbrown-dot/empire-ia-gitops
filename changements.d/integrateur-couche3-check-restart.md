## Intégration : couche 3 de l'anti-glissement, check_restart et mesure live (coordinateur 17/12 20:12Z, point 4)

- nomad/jobs/autoscaler.nomad.hcl : port HTTP donné par Nomad, service à découverte intégrée (provider nomad, pas de
  Consul) avec sonde /v1/health et check_restart (3 échecs, grâce 60 s) : Nomad relance seul l'autoscaler s'il ne
  répond plus. Validé par `nomad job validate` (Nomad 1.10.5).
- roles/verite : etat/garde_derive.txt lit l'API de Nomad à chaque passage (autoscaler en marche ou arrêté, relances
  faites par check_restart, nombre de politiques scaling) au lieu de la ligne figée « pas encore en place ».
- Reste ouvert : aucun job ne porte encore de bloc scaling (les workers Prefect sont dans nomad/brouillons/).
