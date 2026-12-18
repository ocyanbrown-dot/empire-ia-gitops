## Skills de Matt Pocock pour Hermes et les sessions Claude (FOCUS point 2 et point 5, [F-14])

Ocyan 18/12 10:03Z a demandé de mettre en service mattpocock/skills (MIT). Installation par la méthode officielle figée
du README : outil vercel-labs/skills 1.10.1, `add https://github.com/mattpocock/skills/tree/61703f8.../skills/{engineering,productivity} --copy -a claude-code`.
Résultat : 27 skills dans `.claude/skills/` (identiques octet pour octet au commit 61703f8 du 17/12), `skills-lock.json`
à la racine. Chaque session Claude Code, cloud comprise, lit `.claude/skills` du dépôt cloné. Hermes lit la même copie,
poussée par hermes_config dans `~/empire-ia/skills/mattpocock` et déclarée dans `skills.external_dirs` (réglage officiel).
Configuration du dépôt par le skill setup-matt-pocock-skills : bloc « Agent skills » de CLAUDE.md, docs/agents/
(suivi des issues, étiquettes de tri, documents du domaine), étiquettes de tri et `architecture` créées sur GitHub.
Fiche de charte 366 (cadencé : au moins une issue architecture par 72 h, lue par Gatus dans l'API GitHub). Mise à jour
des skills : `npx skills@1.10.1 update -p -y`, puis PR (Renovate ne sait pas recopier les fichiers d'un skill).
- FOCUS point 4 : [F-15] nomme le journal privé de Hermes, le dépôt GitHub privé empire-ia-journal (un fichier par jour, lu par le serveur MCP GitHub de Hermes). Aucun contenu du journal dans ce dépôt public. Refs #109.
- 18/12 14:40Z, FOCUS point 6, [F-16] : barrière « preuve rouge puis vert » (ci/preuve_rouge_vert.py, pytest 9.2.0) dans
  la barrière 1 : une PR qui change du code apporte un test qui échoue sur main et passe sur la tête, sinon rouge.
  Canari de 6 PR fabriquées (tests/test_preuve_rouge_vert.py). Règle écrite dans FOCUS, REGLES_PRODUCTION et CLAUDE.md.
- 18/12 14:35Z, FOCUS point 6, [F-16] : fiche 366 (skills-pocock) passée en type garde selon la charte : mission « toute PR
  de code fusionnée a sa preuve rouge puis vert », SLI mesuré de l'extérieur (json_exporter, #134), canari quotidien (#135).

