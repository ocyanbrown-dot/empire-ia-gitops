### verite : slo-hermes-agent ne sonne plus quand Gatus perd la mesure de hermes-regles (FOCUS point 4)

- Alerte SondeGatusRouge du 31/12 vers 05:17Z : `57-verite.yaml` réécrit à 05:06:40Z, Gatus recharge et efface
  `hermes-regles` (verte à 05:02Z) jusqu'à son prochain battement. L'arrêt voulu de heartbeat-ame était alors lu comme un
  bris. La PR #949 couvrait la perte de heartbeat-ame, pas celle-ci. Refs #913.
- La dernière mesure de `hermes-regles` est lue sur 2 h. Un vrai silence reste un bris : Gatus la passe au rouge après 70 min.
- Preuve : promtool, outils/tests_prometheus/etat_sondes.yml, 2 cas (mesure verte perdue, mesure rouge perdue).
