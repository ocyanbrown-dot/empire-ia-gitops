### verite : slo-hermes-agent ne sonne plus comme un bris quand Gatus recharge sa configuration (FOCUS point 4)

- Alerte du 30/12 18:18Z. Gatus a rechargé sa configuration à 17:35:48Z et perdu la mesure de heartbeat-ame (arrêt voulu du
  19/12) jusqu'à 18:16:27Z. La règle lisait cet arrêt à l'instant même : slo-hermes-agent passait de « arret_voulu » à
  « brisee » et réveillait Hermes pour rien.
- L'arrêt de heartbeat-ame est lu sur 6 h, sauf si elle repasse au vert. La sonde reste rouge dans Gatus.
- Preuve promtool (outils/tests_prometheus/etat_sondes.yml) : rouge sur main (SondeGatusRouge part à 65 min), vert ici ;
  un second cas vérifie que l'alerte part toujours si heartbeat-ame est revenue. Refs #913, #792.
