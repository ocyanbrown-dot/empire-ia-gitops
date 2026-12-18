# Intégration : Gatus lit en direct les alertes de brûlure de l'eau

Avant : la preuve de niveau 5 de l'eau (alertes SloBudget* éteintes) n'était lisible que dans etat/garde_derive.txt, réécrit seulement au passage du rôle verite ; la sonde slo-eau ne lit que le taux d'erreur sur 5 min.

Après : la sonde slo-eau-alertes lit ALERTS dans le Prometheus de la tour toutes les 2 min et n'est verte qu'à zéro alerte de brûlure en feu pour l'eau.
