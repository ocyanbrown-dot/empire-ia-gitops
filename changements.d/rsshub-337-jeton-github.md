## 30/12 : #337 RSSHub — API GitHub authentifiée pour les flux de tendances (FOCUS point 6)

RSSHub (#337, EN SERVICE) sert à Horizon des flux RSS, dont les routes `/github` (dépôts en tendance,
releases, issues). Sans jeton, l'API GitHub plafonne l'appelant anonyme à 60 requêtes/heure : les routes
GitHub de RSSHub se font étrangler et les flux tendance se vident. Avec un jeton, la limite passe à
5 000 requêtes/heure — le flux produit vraiment sa matière.

- **Câblage** : la tâche `rsshub` lit désormais le jeton depuis la variable Nomad `nomad/jobs/rsshub`
  (clé `github_token`) et l'expose en variable d'environnement `GITHUB_ACCESS_TOKEN`
  (le nom attendu par RSSHub). Le secret vit **hors dépôt**, dans la variable Nomad déposée par l'UI —
  jamais commité.
- **Dégradation propre (F-07)** : garde `nomadVarExists`. Tant que la variable est absente ou vide,
  RSSHub démarre normalement en mode anonyme — ce changement **ne demande aucune étape à Ocyan pour
  fusionner et se déployer**. Le dépôt du jeton est une action d'exécution séparée (coller une valeur
  dans l'UI Nomad), pas un verrou de fusion.
- **Prise d'effet** : `change_mode = "restart"`. Dès que le jeton est collé dans la variable, Nomad
  re-rend le gabarit et redémarre la tâche ; l'API GitHub devient authentifiée sans toucher au dépôt.

Refs #337
