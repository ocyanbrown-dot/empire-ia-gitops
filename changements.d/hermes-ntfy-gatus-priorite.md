# ntfy et gatus : priorité 75, plus aucun job du dépôt ne peut les évincer

FOCUS point 3. Refs #845. Le 28/12 de 19:09Z à 20:07Z environ, `porte-embeddings` (priorité 70) a évincé `ntfy` et `gatus`
(priorité 60) du VPS : 86 envois d'Alertmanager vers ntfy ratés, d'où `SloBudgetAlertmanagerLivraison`. Nomad n'évince un
job que si sa priorité est inférieure d'au moins 10 : ils passent de 60 à 75. Test : `tests/test_alertes_priorite.py`.
Posé dans Nomad le 28/12 à 21:41Z, sur place, sans redémarrage. Retour : `nomad job revert ntfy 1`, `nomad job revert gatus 0`.
