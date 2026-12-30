## 30/12 02:20Z : le compte du squelette ne bloque plus le passage GitOps (FOCUS point 2)

Le rôle production_flux attendait la fin de squelette.py (lecture de 7 jours de Langfuse : 484 s mesurées le 29/12), puis
ignorait son résultat. Hermes refait ce compte chaque heure. Le passage ne le lance plus que si etat/squelette.txt manque
ou a plus de 3 h. Les passages de #916 et #918 ont duré 1 384 s et 1 057 s, pour 360 s permises.

Test : tests/test_squelette_hors_passage.py. Refs #876.
