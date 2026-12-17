## 17/12 19:45Z : intégration, coordination de toutes les sessions et de Hermes par GitHub Issues (FOCUS point 1)
- Ocyan 17/12 19:05 UTC « GO » : une issue par tâche, prise avant de toucher quoi que ce soit, PR liée à son issue,
  questions pour lui en commentaire (question-ocyan), CODEOWNERS, Hermes branché par github/github-mcp-server.
  Agent Mail abandonné ; Beads seulement si GitHub est trop lent.
- Fait sur GitHub (API REST) : étiquettes en-cours, question-ocyan, bloque et session:eau|squelette|pieces|modules|
  integration|hermes ; issues #17 à #23, une par tâche ouverte, chacune prise par sa session ; question d'essai sur #23.
- docs/REGLES_PRODUCTION.md (chargé par CLAUDE.md pour chaque session et par SOUL.md pour Hermes) : la règle complète.
  Toutes les sessions agissent sous le même compte GitHub : « personne n'est assigné » se lit par les étiquettes
  session:<nom> + en-cours.
- Barrières : job « 0. Issue liée » refuse une PR dont le corps ne cite aucune issue (Closes #N ou Refs #N) ; la fusion
  automatique ne prend donc plus une PR sans issue.
- .github/CODEOWNERS : quelle session touche quels dossiers. Indicatif : un seul compte et pas de protection de branche
  sur ce dépôt privé gratuit, donc GitHub ne l'impose pas ; la règle l'impose.
- Rôle coordination_github (VPS, isolé) : github-mcp-server 2.4.1 (version lue sur formulae.brew.sh le 17/12) posé dans
  ~/.local/bin, archive vérifiée contre le fichier de sommes de la release ; preuve etat/coordination.txt (chaque issue
  ouverte, sa session, en-cours, questions pour Ocyan) lue avec le jeton d'Ocyan, sinon « jeton : ABSENT ».
- hermes_config : l'entrée github de Hermes passe sur github-mcp-server (outils context, issues, labels, pull_requests,
  projects, repos) seulement quand le binaire et ~/.config/empire/github_token sont là ; le jeton est lu au lancement,
  jamais écrit dans config.yaml ni dans Git. Aucun jeton Claude dans GitHub.
- Registre : ligne 78 DÉCIDÉ (Ocyan 17/12 19:05 UTC « GO »), ligne 241 marquée doublon de 78.
- Reste : le tableau Projects « Empire IA » (l'API de ce dépôt ne crée pas de Projects v2 ; Hermes le crée avec
  projects_write une fois le jeton posé) ; github-mcp-server dans Molecule après la PR #9 (lots Molecule).
- Fragments (go de la coordination 17/12 19:21Z) : changements.d/<branche>.md, un fichier par PR ; CHANGEMENTS.md figé.
  Barrière : CHANGEMENTS.md intact, un fragment ajouté qui cite « FOCUS point N » (ou « intégration » dans son titre).
  Les PR d'intégration #8, #9, #11, #13, #14 et celle-ci ont déplacé leur entrée dans leur fragment.
- ntfy (coordination 17/12 19:21Z) : questions_ocyan.py (colle, aucun modèle), minuterie systemd toutes les 2 minutes :
  chaque nouveau commentaire sur une issue question-ocyan part en ntfy à Ocyan (lien vers le commentaire), avec le
  ntfy.env déjà utilisé par compte_modules.py ; compte dans etat/questions_ocyan.txt et etat/coordination.txt. Rien
  tant que le jeton GitHub n'est pas posé. Essai `--tester` joué en CI.
- Preuve renforcée (coordinateur 17/12 19:34Z) : chaque passage fait un vrai appel au github-mcp-server (initialize puis list_issues en stdio) et écrit « appel MCP réel » dans etat/coordination.txt. Molecule télécharge et lance le binaire (lot outils) pour attraper un mauvais nom d'archive avant le VPS.
