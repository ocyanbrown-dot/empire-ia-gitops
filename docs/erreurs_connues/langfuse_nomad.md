# Erreurs connues : job Nomad langfuse (nomad/jobs/langfuse.nomad.hcl)

Complète docs/erreurs_connues/langfuse_tour.md (pannes 6 à 9 : port 9000, secrets, noms de service, schéma v4), [R-15].

- Lu le : 02/01/2027, par : Hermes (alertes)
- Sources lues : doc Nomad « check_restart » ; hashicorp/nomad#25318 (ouverte, reproduite par un mainteneur).

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Langfuse redémarre en boucle, toutes ses tâches ensemble, sans jamais répondre | la sonde est au niveau du groupe : sa grâce part à la création de l'allocation, pas au démarrage de web ; si le démarrage dépasse grace + les échecs permis, l'allocation entière est relancée et ClickHouse repart à froid | Nomad 1.9.6 au moins (#25318) | oui : 02/01, sept tâches relancées ensemble à 08:12, 08:18, 08:22 et 08:27Z (container_start_time_seconds), disque sdb de la tour occupé à 85-91 %. L'événement Nomad n'a pas été lu : le lien est déduit du rythme | 4 | 4 | 3 | grace 15m, healthy_deadline 20m, progress_deadline 30m | tests/test_langfuse_demarrage.py | hashicorp/nomad#25318, mesures Prometheus (issue #793) |
