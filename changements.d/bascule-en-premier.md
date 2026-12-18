## Intégration : ansible-pull de la tour joué en premier

- Le passage du VPS de 00:40 ET (18/12) a été arrêté par sa limite de 30 min à 01:10 ET, VPS saturé, avant d'atteindre le rôle ansible_pull_tour : la tour ne devenait jamais le contrôleur.
- site.yml : le rôle ansible_pull_tour a son propre play, juste après « Contrôleur, début », avant les plays du VPS.
