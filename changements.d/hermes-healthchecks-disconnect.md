## healthchecks n'est plus remplacé quand la tour rate un battement Nomad (#654) — FOCUS point 6

Le 01/01, le cycle de 22:19Z du canari a échoué et `slo-healthchecks` est restée rouge jusqu'au cycle suivant, réussi.
Cause : la tour, à plus de 90 % de CPU, a raté un battement Nomad vers 22:20Z. Nomad a remplacé l'allocation
(`90f64bfe` puis `e4de0155`, Prometheus) pendant les 160 s de silence que le canari mesure.

Bloc `disconnect` (`lost_after = "10m"`, `replace = false`), comme Prometheus (#1103). Il ne règle pas la charge de la
tour (#746). Test : `tests/test_healthchecks_disconnect.py`.

Retour : annuler ce commit.
