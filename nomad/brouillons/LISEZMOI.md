# Jobs Nomad en attente

Tout fichier de `nomad/jobs/` est soumis seul à Nomad par ansible-pull (toutes les 30 min).
Ici, les jobs qui ne doivent pas encore partir :
- prefect-worker et prefect-worker-portable : brouillons d'avant le lot 7 (pool « calcul », installation par curl).
  Le serveur Prefect tourne sur la tour (127.0.0.1:4200, tunnel 4200 pour le VPS) et les workers systemd
  prefect-worker-tour et prefect-worker-vps portent les files nommées (tour, vps) et leurs canaris.
  Depuis l'Issue #47 (17/12), le travail sans machine imposée (file « commun ») a en plus des copies gérées par Nomad :
  `nomad/jobs/prefect-worker-commun.nomad.hcl` (classe calcul, 1 à 4 copies selon le CPU réservé, Nomad Autoscaler).
  Ces deux brouillons restent ici comme trace ; ils ne partent pas tels quels.
