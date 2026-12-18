### Intégration : scan TruffleHog sans machine imposée, preuve de Nomad par défaut ([R-18])

- Job prefect-worker : nouvelle file « nomad » écoutée par tout worker posé par Nomad, sauf celui du VPS (plafond 30 %).
- Worker Windows : git (MinGit) et TruffleHog trouvés par son bloc env, chemin écrit en entier.
- fuites_depot.py --deployer-nomad : code tiré du dépôt (branche valide), une fois par jour, première exécution tout de
  suite ; TruffleHog borné à 85 % des cœurs.
- La tour déploie (rôle prefect_worker).
