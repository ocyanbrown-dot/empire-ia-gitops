## 29/12 : un passage ansible-pull ne repousse plus bertopic-groupes ni fuites-depot (FOCUS point 6)

Même défaut que les canaris (#879) : le rôle prefect_worker redéploie ces flux à chaque passage, et sans anchor_date
Prefect repart de l'heure du redéploiement. Le 29/12, bertopic-groupes n'a pas été lancé entre 06:12Z et 09:00Z, et sa
sonde est rouge depuis 07:46Z sans aucun échec du flux. Ancres fixes : bertopic-groupes à la minute 27, fuites-depot à
la minute 47 (chaque heure par machine, chaque jour à 10:47Z pour fuites-depot-nomad).

Test : tests/test_bertopic_fuites_ancre_fixe.py (3 échecs sur main, vert ici). Refs #755.
