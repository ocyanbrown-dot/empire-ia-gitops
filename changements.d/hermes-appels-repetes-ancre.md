## appels-repetes : ancre fixe, un redéploiement ne repousse plus son passage (FOCUS point 4)

Le 30/12 à 02:05Z, le module 104 est descendu de 5 à 4.5 sans panne : aucun flux fini pendant 78 min. Le `prefect.yaml`
déclarait `interval: 1800` sans `anchor_date` ; Prefect ancre alors l'horaire à l'heure du déploiement, et chaque
`prefect deploy --all` repousse le passage suivant de 30 min.

Correctif : `anchor_date` fixe (passages à :12 et :42). `tests/test_prefect_yaml_ancre_fixe.py` refuse tout intervalle sans
ancre dans les `prefect.yaml` du dépôt.

Closes #921.
