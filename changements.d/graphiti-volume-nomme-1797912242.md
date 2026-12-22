## 21/12 23:30Z : session essai-2112, falkordb Nomad monte le vrai volume nommé (FOCUS point 5)

Refs #650. Correctif du bogue qui gardait Graphiti en panne depuis la migration en job Nomad ; le compose maison de FalkorDB est enfin remplacé par le job Nomad officiel qui lit les vraies données.

- Le groupe `falkordb` montait son volume avec `volumes = ["graphiti_falkordb_donnees:/var/lib/falkordb/data"]`. Le pilote docker de Nomad prend cette syntaxe pour un **bind de chemin relatif** (dossier vide de l'allocation), pas le volume Docker nommé : la base démarrait vide, le MCP s'authentifiait contre le vieux conteneur compose (vrai volume, autre mot de passe) → `AuthenticationError`, ~900 redémarrages. `volumes.enabled` était déjà actif (ce n'était pas la cause).
- Correctif : stanza `mount { type = "volume" source = "graphiti_falkordb_donnees" target = "/var/lib/falkordb/data" }`. Vérifié en prod (job soumis à la main le 21/12) : `docker inspect` montre `type=volume`, données réelles (graphes `default_db` + `canari-graphiti`), `/health:8020` healthy, 0 redémarrage ; vieux conteneur compose arrêté proprement, volume jamais recréé.
- tests/test_falkordb_nomad.py exige désormais le `mount { type = "volume" }` (plus la vieille ligne `volumes =`).
- docs/erreurs_connues/graphiti_tour.md : panne ajoutée au tableau des pannes rencontrées après l'installation.
- Sans ce correctif au dépôt, le prochain passage GitOps redéploierait la version cassée et recasserait Graphiti.
