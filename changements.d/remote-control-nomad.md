## 19/12 10:30 PM ET : session remote-control-nomad, Remote Control de Claude Code en job Nomad (FOCUS point 3)

Issue #656, registre 5. Ocyan 19/12 9:35 PM ET : « tu l'enlèves au vps aussi. uniquement nomad l'aura ».

- nomad/jobs/claude-rc.nomad.hcl : `claude remote-control` (mode serveur, ~/sessions) lancé par Nomad, binaire officiel
  2.1.337 apporté par artifact (somme du manifest.json), jeton claude.ai dans la variable Nomad nomad/jobs/claude-rc,
  rendu à la variable quand Claude Code le rafraîchit (tâche « jeton », API des tâches) ; état de l'hôte écrit dans
  nomad/jobs/claude-rc/etat (tâche « etat ») ; placé sur toute machine qui annonce meta.sessions_claude=oui.
- nomad/jobs/canari-claude-rc.nomad.hcl : toutes les 6 h, relance l'hôte s'il n'a aucune session au travail et attend
  « Connected » en moins de 5 min.
- Sonde au corps Gatus claude-rc-connecte (56-modules), objectif Sloth slo/claude-rc.yaml, fiche 5 réécrite.
- site.yml (meta posée depuis host_vars), host_vars/tour.yml (sessions_claude: oui) ; le VPS n'est pas candidat (ni dépôt
  GitOps ni ~/relais, plafond 55 %).
- docs/erreurs_connues/claude_rc.md (9 pannes connues, doc officielle) ; tests/test_claude_rc_nomad.py rouge sur main,
  vert sur la tête.
