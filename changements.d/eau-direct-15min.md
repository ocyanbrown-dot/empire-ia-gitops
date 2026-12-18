# Intégration : l'eau en direct, exécutions par machine sur 15 minutes

- Ocyan 18/12 18:27Z (« t'as juste besoin de voir en live que la charge elle travaille sur mon PC portable puis sur la
  tour ») : etat/eau.txt et eau.json disent maintenant, à chaque passage (toutes les 2 min), combien d'exécutions
  Prefect chaque machine a finies sur les 15 dernières minutes et lesquelles (nom du déploiement), lu dans l'API
  officielle de Prefect (POST /flow_runs/filter puis POST /deployments/filter).
- Test : tests/test_eau_direct_15min.py (rouge sur main, vert ici).
