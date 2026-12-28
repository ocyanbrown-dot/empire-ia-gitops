## 28/12 : Hermes (alertes), gatus-fonctions n'est plus évincé par les commandes de session (FOCUS point 3)

Refs #722. slo-battements et canari-battements rouges le 28/12 : gatus-fonctions évincé 15 fois en 31 min, témoin
repoussé à chaque départ, manque attendu masqué.

- nomad/jobs/gatus-fonctions.nomad.hcl : priorité 40 -> 55, déjà posée dans Nomad le 28/12 à 07:23Z ; le dépôt la remettait
  à 40 à la prochaine pose.
- Reste dans #722 : ne pas pousser au démarrage dans une tranche entamée ; compter le premier manque d'une série neuve.
