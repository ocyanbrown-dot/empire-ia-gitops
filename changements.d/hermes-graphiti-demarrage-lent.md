## graphiti-mcp a 5 min pour démarrer avant que Nomad le relance (#1150) — FOCUS point 6

`graphiti-sante` clignote depuis 13:58Z le 02/01. Après #1148 (345 → 256 Mo), la nouvelle version a été relancée
3 fois en 7 min, puis Nomad est revenu à l'ancienne. Le passage GitOps suivant a recommencé la même boucle.

Cause, déduite de Prometheus et du job : `check_restart` tuait le conteneur 150 à 180 s après son départ, alors que le
serveur met jusqu'à 4 min à répondre sur la tour chargée. `grace` passe de 90 s à 5 min, pour `graphiti-mcp` seulement.

Effet secondaire : après un démarrage, un serveur bloqué est relancé plus tard (environ 6 min au lieu de 3).

Non prouvé : les événements Nomad n'ont pas été lus. Le prochain déploiement le dira : un seul départ de conteneur, pas
de retour à 345 Mo.

Test : `tests/test_graphiti_demarrage_lent.py`. Retour : annuler ce commit.
