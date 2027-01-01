### Backstage : une commande de session ne l'évince plus (FOCUS point 6)

- 01/01 : Backstage (priorité 50) évincé à 12:40Z et 12:41Z par deux `session-commande-empire-ia-tour-origine` (priorité 60,
  512 Mo). Motif lu dans Nomad : « Preempted by alloc ID ». Refs #838.
- Priorité de Backstage de 50 à 55 : Nomad n'évince qu'à partir de 10 points d'écart. Même remède que gatus-fonctions (#722).
- Contrepartie : sans place, une commande de session évince un autre job de priorité 50 ou moins, ou attend.
- Non couvert : les remplacements de Backstage à chaque fiche fusionnée, et `backstage-image` (priorité 65).
- Preuve : tests/test_backstage_priorite.py, rouge à 50, vert à 55.
