### gatus_preuves : un échec d'aide ou de Renovate est dit tout de suite (FOCUS point 4)

- Alertes SondeSansMesure du 29/12 (slo-renovate) et du 30/12 (slo-aide). preuves.sh n'envoyait que des succès : aide a
  échoué le 30/12 à 07:24Z sans que Gatus le sache, puis la mesure a disparu à un rechargement de Gatus.
- Un échec mesuré (résultat d'aide autre que success ou vieux de plus de 30 h, tableau de Renovate vieux de plus de 26 h,
  PR de Renovate ouverte depuis 7 jours) envoie maintenant false. Une lecture impossible n'envoie toujours rien.
- Effet attendu une fois posé : slo-aide et slo-renovate passent de « sans mesure » à rouge tant que leur cause demeure.
- Preuve : tests/test_preuves_echec_mesure.py. Refs #706.
