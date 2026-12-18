# Intégration : le portable a son worker Prefect dans le pool eau

Avant : le portable n'avait aucun worker Prefect ; il restait à 2 % pendant que le VPS montait, et le code d'étape plantait sous Windows (os.uname).

Après : uv installe Prefect 3.9.8 sur le portable, un worker (file portable + file commune, limite 2) tourne en tâche planifiée seulement sur le secteur et parle au serveur de la tour par le maillage ; canari et étape déployés sur sa file ; Gatus voit la file.
