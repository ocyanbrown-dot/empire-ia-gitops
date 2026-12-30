### battements (55) : canari-battements ne sonne plus à tort après deux rechargements de Gatus

- FOCUS point 4. Gatus remet ses compteurs à zéro à chaque rechargement ; la série des manques renaît à 1 et `increase()`
  ne voit pas ce résultat. Le 30/12, deux rechargements en 45 min ont mis la sonde au rouge vers 16:56Z, alors que le
  témoin avait été vu rouge et vert dans l'heure. La requête lit maintenant l'état de la sonde témoin (0 et 1 vus dans
  l'heure). Tests promtool et pytest. Refs #722.
