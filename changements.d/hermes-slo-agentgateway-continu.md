## 31/12 04:05Z : l'alerte GLM d'agentgateway ne se réannonce plus toutes les 30 min (FOCUS point 4)

La sonde `transaction-glm` passe toutes les 30 min et l'objectif comptait ses passages sur 30 min : la fenêtre était vide
juste avant chaque appel, l'alerte s'éteignait environ 30 s puis repartait comme nouvelle. L'objectif lit maintenant l'état
de la sonde, comme `glm-flash`. Il reste rouge tant que Ghost répond 503 : rien n'est mis en sourdine.

Test : tests/test_slo_agentgateway.py et outils/tests_prometheus/sloth_agentgateway.yml. Refs #975.
