## 30/12 03:35Z : slo-hermes-agent ne passe plus au vert à tort (FOCUS point 4)

Quand Gatus perdait la mesure de `heartbeat-ame`, l'objectif ne lisait plus que `hermes-regles` et passait au vert, puis
l'alerte repartait comme nouvelle. Une minute compte maintenant seulement si les deux sondes sont mesurées. L'objectif
reste rouge tant que `heartbeat-ame` est en pause : rien n'est mis en sourdine.

Test : tests/test_slo_hermes_agent.py et outils/tests_prometheus/sloth_hermes_agent.yml. Refs #792.
