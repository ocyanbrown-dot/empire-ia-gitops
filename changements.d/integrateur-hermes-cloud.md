## 17/12 19:20Z : intégration, plus aucune carte « Give Claude access to this repository? » (FOCUS point 3)

- Cause : la règle de SOUL.md faisait ouvrir à Hermes une NOUVELLE session cloud par tâche kanban
  (`claude --cloud "<tâche>" -n`). Lancée depuis ~/empire-ia, qui n'a pas de remote GitHub (branche master), la CLI
  téléverse une copie (commit « seed » sur master) au lieu de cloner GitHub ; la session n'a donc pas le droit de
  pousser et appelle add_repo, qui fait apparaître la carte chez Ocyan. Une carte par nouvelle session (3 entre 18:45
  et 18:50Z), et 6 sessions bloquées sur « je fusionne dans main ? » ou « où j'envoie ce commit ? ».
- Correctif : Hermes met ses tâches en file dans LA session déjà autorisée (`claude -p … --cloud <id>`, méthode
  officielle), id dans ~/empire-ia/config/session_cloud_hermes (rôle hermes_config) ; jamais de nouvelle session ;
  branche claude/hermes-<nom> + PR, fusionnée seule (fusion_auto accepte claude/hermes-*) ; jamais add_repo ; aucune
  tâche qui chevauche l'eau, le squelette, les pièces, les modules ou l'intégration.
