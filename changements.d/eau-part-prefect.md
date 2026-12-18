# Intégration : part du travail de chaque machine dans l'eau

Coordination 18/12 17:19Z, point 3 : prouver la part du portable. `eau_mesure.py` lit à chaque passage, dans l'API
officielle de Prefect (`POST /flow_runs/filter`), les exécutions finies sur la dernière heure et les compte par file
du pool « eau » (vps, tour, portable, commun), réussies ou en échec. Le chiffre va dans `etat/eau.txt` et `eau.json`
(`part_prefect`). Aucun nouveau script : c'est une lecture de plus dans le script existant (colle). Prefect
illisible est écrit tel quel, rien n'est inventé. Test rouge d'abord : `tests/test_eau_part_prefect.py`.
