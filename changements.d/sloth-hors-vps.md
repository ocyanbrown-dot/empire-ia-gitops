### Intégration : Sloth et tout job Nomad tenus hors du VPS ([F-18], [F-25])

- 19/12 22:24 ET : Nomad a placé verite-sloth sur le VPS (image tirée, serveur démarré) et le VPS est monté à 39.9 %.
  Sloth est exclu du VPS (classe leger), et le test vps_epargne refuse tout job sans cette contrainte ni raison
  « # vps : » (worker Prefect du VPS, Trivy qui scanne la machine).
