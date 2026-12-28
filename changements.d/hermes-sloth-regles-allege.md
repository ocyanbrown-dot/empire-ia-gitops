# sloth-regles : les échecs lus directement

FOCUS point 3. Refs #836. `error_query` de `slo/sloth.yaml` calculait `total - (total - échecs)`, égal à `échecs`. Il lit
maintenant les échecs directement : 2 calculs de `rate` par fenêtre au lieu de 4 (total compris). L'objectif et les alertes
ne changent pas. Test : `tests/test_sloth_regles_allege.py`. Ne suffit pas à éteindre `TacheNomadAuBoutDeSaPart` : la part
de CPU du job reste à relever. Pas encore posé sur la tour.
