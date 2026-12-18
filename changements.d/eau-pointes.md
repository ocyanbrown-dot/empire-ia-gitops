# Intégration : les pointes du VPS sont nommées

Avant : etat/eau_cause_vps.txt ne montrait que la fenêtre de 30 min (20,4 % à 11:00 ET le 18/12), qui lisse les pointes de 64 % et 77 % vues par l'eau sur 2 min.

Après : quand le travail des services des 5 dernières minutes dépasse le plafond, eau_cause ajoute une ligne datée à etat/eau_pointes_vps.txt avec les unités qui l'ont pris.
