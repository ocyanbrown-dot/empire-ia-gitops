## SLO réconciliateur : le résultat du test quotidien survit à un rechargement de Gatus (Refs #992, #459)

FOCUS point 4. Le 01/01, un rechargement de Gatus a effacé `test-reconciliateur` vers 14:37Z. Ce test ne passe qu'une fois
par jour : 6 h plus tard, l'objectif n'avait plus de mesure et `SondeSansMesure` est partie, sans panne.

- `slo/reconciliateur.yaml` lit le dernier résultat sur 26 h. Un échec reste vu tout de suite ; un test qui ne revient
  jamais est vu après 26 h au plus.
- Tests : `tests/test_slo_reconciliateur.py` et `outils/tests_prometheus/sloth_reconciliateur.yml`.
- Non couvert : les preuves 3 et 4 de la fiche 30 (niveau 2 jusqu'au prochain test), suivies dans #992.
