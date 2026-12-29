## 29/12 : un passage ansible-pull ne repousse plus le témoin de Prefect (FOCUS point 6)

Le rôle prefect_worker redéploie les canaris à chaque passage. Sans anchor_date, Prefect repartait de l'heure du
redéploiement : le témoin horaire était repoussé d'une heure, et sauté quand deux passages se suivaient à moins d'une
heure (sonde canari-prefect-automation rouge à 05:22Z et 07:19Z le 29/12). L'horaire a maintenant une ancre fixe :
canari à la minute 3 puis toutes les 10 min, cache aux minutes 7 et 37, témoin à la minute 17.

Test : tests/test_canari_prefect_ancre_fixe.py (attendu rouge sur main, vert ici). Refs #423.
