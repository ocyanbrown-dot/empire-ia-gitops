# Intégration : délai de changement DORA mesuré en histogramme Prometheus

Coordination 17/12 22:02Z (Ocyan : « trouver le tempo… une cadence élevée en continu ») : delais.py publie maintenant
empire_gitops_valide_a_applique_secondes, histogramme Prometheus officiel (seuils 1, 2, 3, 5, 10, 20, 30 et 60 min) du
délai entre « valide » et l'application, à côté des compteurs existants. Délai p50/p95 :
histogram_quantile(0.95, rate(empire_gitops_valide_a_applique_secondes_bucket[1d])) ; fréquence de déploiement :
increase(empire_gitops_commits_appliques_total[1h]). Essai : python3 roles/ansible_pull/files/delais.py --tester.

Refs #21
