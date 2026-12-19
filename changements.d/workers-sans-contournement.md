### Intégration : anciens workers Prefect masqués, Hermes ne peut pas les relancer

- Ocyan 19/12 01:37Z : « est-ce que les anciens vont toujours se réactiver? ». Le worker de chaque machine est le job
  Nomad prefect-worker, seule source. tour-1 et vps-1 : unité arrêtée, désactivée, masquée ; tâche du portable
  désactivée et arrêtée ; rien n'est plus déclaré pour les relancer. Hermes : approvals.deny refuse de lancer un
  worker, de toucher aux unités prefect-worker, à EmpireIA-Prefect, ou d'arrêter le job Nomad. Molecule vérifie le
  masque. docs/erreurs_connues/hermes_config.md écrit ([R-15]).
