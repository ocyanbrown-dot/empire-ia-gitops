## Prometheus n'est plus arrêté quand la tour rate un battement Nomad (#654) — FOCUS point 6

Le 01/01 à 22:20:15Z, la tour, à plus de 90 % de CPU, a raté un battement Nomad. Nomad a déclaré l'allocation de
`verite-prometheus` perdue et l'a arrêtée alors qu'elle était saine : environ 2 min sans mesure, plus de 100 sondes
Gatus rouges, modules 26, 47 et 334 descendus sans panne propre.

Bloc `disconnect` (`lost_after = "10m"`, `replace = false`), comme Gatus, ntfy, LiteLLM et Langfuse. Posé sur place le
01/01 à 22:35Z, sans redémarrage. Il ne règle pas la charge de la tour (#746).

Retour : `nomad job revert verite-prometheus 3`.
