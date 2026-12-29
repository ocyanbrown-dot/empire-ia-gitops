### battements (55) : un rechargement de Gatus n'est plus compté comme une panne du témoin

- FOCUS point 4. Gatus remet ses compteurs à zéro à chaque rechargement ; la série du témoin renaît à 1 et `increase()`
  ne voit pas ce résultat. Le 29/12, de 04:35Z à 05:17Z environ, l'objectif a compté une panne alors que le témoin
  produisait des résultats. Essai sur Prometheus de la tour : erreur sur 6 h de 11,25 % à 0 % ; la vraie coupure de Gatus
  du 28/12 au soir reste comptée. Tests promtool et pytest, rouges avant, verts après. Refs #722.
