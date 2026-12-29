### restic (268) : un redémarrage de Gatus n'efface plus la mesure

- FOCUS point 6. `slo-restic` était sans mesure alors que la sauvegarde du 28/12 à 09:21Z avait réussi : Gatus a
  redémarré à 14:01Z, et il ne republie un battement externe qu'à l'envoi suivant (un par jour). L'objectif lit
  maintenant le dernier résultat des 26 dernières heures. Requête essayée sur Prometheus de la tour le 29/12 :
  ancienne = aucune série, nouvelle = 0 erreur sur 5 min et sur 3 jours. Refs #706.
