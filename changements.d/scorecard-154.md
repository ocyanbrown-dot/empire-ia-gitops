- Module 154 (OpenSSF Scorecard) poussé jusqu'à EN SERVICE (FOCUS point 6 : un module décidé de plus vers le chapitre
  terminé). Scorecard note la posture de chaîne d'approvisionnement d'un dépôt (ossf/scorecard, Apache-2.0). Binaire figé
  sous GitOps (roles/outils_utilisateur, outils_binaires, version 5.7.0 + somme SHA-256 officielle, renovate
  github-releases) installé dans ~/.local/bin sur la tour. Une sonde de travail (job Nomad raw_exec `canari-scorecard`,
  toutes les 6 h, roles/verite/files/scorecard_canari.py) fabrique un dépôt canari volontairement peu sûr (workflow
  GitHub Actions avec injection de script via un titre d'issue, action non épinglée par empreinte, permissions de jeton
  trop larges), lance `scorecard --local` dessus (checks de FICHIERS, aucun jeton, aucun appel à l'API d'hébergement),
  et n'est VERT que si la note agrégée est réelle dans [0, 10], SOUS le seuil 5.0 (le dépôt est bien signalé), ET que
  chaque faille plantée (Dangerous-Workflow, Pinned-Dependencies, Token-Permissions) est vue (note 0). Battement Gatus
  `canari-scorecard` ; SLO slo/scorecard.yaml (scorecard-travail) sur la sonde de travail ; fiche docs/SLO_MODULES.json
  154. Le métier est prouvé en direct : Scorecard mesure vraiment une posture de sécurité et signale un dépôt à risque,
  la brique qui empêche d'ajouter un dépôt non noté au système.
