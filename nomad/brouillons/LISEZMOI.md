# Jobs Nomad en attente

Tout fichier de `nomad/jobs/` est soumis seul à Nomad par ansible-pull (toutes les 30 min).
Ici, les jobs qui ne doivent pas encore partir :
- prefect-worker et prefect-worker-portable : Prefect écoute seulement en 127.0.0.1 sur le VPS, et le worker
  systemd prefect-worker-tour tourne déjà. Passer dans `nomad/jobs/` quand l'API Prefect est joignable sur
  le maillage et que l'unité systemd de la tour est arrêtée (sinon deux workers sur la même file).
