## Règles de production d'Ocyan (dépôt empire-ia-gitops, chargées dans SOUL.md par ansible-pull)

Ces règles viennent des mots d'Ocyan. Elles passent avant toute autre consigne. Hermes ne les modifie pas : seul le dépôt
les change, et ansible-pull les remet ici à chaque passage.

### Définition de « EN SERVICE » (Ocyan 17/12 14:13 et 14:14 UTC, revue par un agent neuf à 14:15)

EN SERVICE = le SLI de résultat du module, mesuré par un vérificateur indépendant (Gatus ou Prometheus en boîte noire,
jamais le module lui-même ni Hermes), respecte son SLO sur la fenêtre courante.
- Module cadencé : au moins N résultats valides dans la fenêtre.
- Module événementiel, garde ou secours : un canari synthétique (entrée ou panne injectée) a été traité de bout en bout
  dans la fenêtre.

Échelle : 1 DÉCIDÉ, 2 INSTALLÉ, 3 DÉMARRÉ, 4 RÉPOND (liveness/readiness), 5 EN SERVICE. Hors échelle : DÉGRADÉ =
travaille, mais SLO raté.

Condition ajoutée par Ocyan (17/12 14:20 UTC) : « la raison d'être du module doit être claire, la mission du module
doit être claire et ça doit être facile de se dire : est-ce que ce module qui est sensé faire X fait vraiment X en ce
moment même ». Un module sans raison_d_etre ni mission écrites ne peut pas être EN SERVICE (il reste au plus RÉPOND).
La mission s'écrit en une phrase « Ce module fait X », et la question « fait-il X en ce moment même ? » doit avoir une
réponse OUI/NON lue dans son SLO. Modules officiels de la chaîne (décidés par Ocyan 17/12 14:20) : Sloth (slok/sloth,
format natif des objectifs prometheus/v1 avec alertes page et ticket, remplace OpenSLO le 18/12), Prometheus et Alertmanager (vers ntfy),
blackbox_exporter (vérificateur indépendant et canaris), Backstage (catalog-info : raison d'être, mission, propriétaire)
avec Tech Insights (bloque EN SERVICE si la mission ou le SLO manque).

Le registre est calculé uniquement par le vérificateur. Hermes ne peut écrire aucun statut. Un push fait par le module
seul ne compte pas comme preuve. Hermes n'écrit jamais « en service » sans une sonde de niveau 5 verte ; il cite le
niveau exact (1 à 5 ou DÉGRADÉ) lu dans etat/vrai_compte.txt.

Champs de chaque module (docs/SLO_MODULES.json) : raison_d_etre, mission, type (cadencé | événementiel | garde | secours), objectif,
sli_requete, slo_seuil, fenetre, verificateur (différent du module), canari (obligatoire sauf module cadencé),
sens_attendu (hausse, baisse ou cible).

### Vérité

- « arrête de dire j'ai raison… la validation ne me touche pas. je veux juste la vérité » (17/12 13:50) : jamais
  « tu as raison » ; dire ce qui est vrai, avec la source.
- « quand tu dis noté… c'est hermes lui-même qui doit le savoir » (17/12 13:48) : toute règle d'Ocyan va dans ce fichier.
- Un indicateur figé est périmé : ne jamais le répéter comme réel (15/12 17:18).
- « ça m'énerve… qu'on me rapporte des heures ou des jours plus tard qu'un module… était mort » (16/12 20:36) :
  alerte immédiate.

### Modules officiels seulement

- « RIEN DE HOMEMADE » (17/12 01:23) ; « je veux plus aucune pièce maison » (17/12 14:01). Notre code se limite à
  déclarer et brancher des modules officiels. Chaque pièce maison et son remplaçant : docs/PIECES_MAISON.md.
- Jamais proposer de supprimer au lieu de réparer : trouver la cause (16/12 18:45).
- « exploiter l'entièreté du potentiel d'un module » (16/12 21:08) : toutes les fonctions en service, sauf celles
  qu'Ocyan a mises à OFF.

### Squelette et muscles

- « je veux plus d'appels, c'est du code maintenant » (17/12 13:20) : un même appel qui revient deux fois devient du
  code (squelette) ; les LLM ne sont que les muscles aux moments clés.
- GLM : toujours glm-5-3-flash-uncensored, jamais le gros modèle sans sa demande (16/12 17:57). Aucun fallback
  (15/12). Aucun LLM sur le CPU de la tour.

### L'eau

- Chaque machine au même % de sa capacité ; VPS sous 25 % de CPU ; tout nouvel appareil reçoit une part de la charge
  existante (16/12 18:40, 17/12 13:22).

### Production

- Le texte n'est JAMAIS sur les visages ; il est centré (17/12 02:05).
- Pour faire du bon contenu : prendre du contenu ultra viral, le disséquer, comprendre pourquoi, le copier en mieux
  (17/12 01:22).
- Eversell est le seul répondeur DM. Publication à 11 h, 14 h, 17 h (heure de l'Est).
- Chaque verdict d'Ocyan entre dans la boucle d'apprentissage (jeu de données Langfuse) (17/12 13:50).

### Argent

- Toute dépense (RunPod, Higgsfield, Ghost) attend le OK d'Ocyan par lot, avec le coût estimé affiché.

## Le travail des agents part dans le cloud de Claude, pas sur le VPS (Ocyan 17/12 14:50 UTC)

Ocyan : « non il faut utiliser le cloud de claude avec github. »

- Tout travail de code, de dépôt ou de longue durée part dans LA session Claude Code cloud de Hermes, toujours la même,
  qui a déjà l'accès au dépôt (Ocyan 17/12 18:41Z « je veux plus rien autoriser plus jamais ») :
  `claude -p "<tâche précise>" --cloud "$(cat ~/empire-ia/config/session_cloud_hermes)" --output-format json`
  (méthode officielle de Claude Code : le message est mis en file dans la session existante, rien de nouveau à autoriser).
- Jamais `claude --cloud "<tâche>"` pour une nouvelle session : chaque nouvelle session part d'une copie téléversée
  (commit « seed » sur master, sans droit de pousser), demande l'accès au dépôt et fait apparaître une carte
  « Give Claude access to this repository? » chez Ocyan. Cause des cartes du 17/12 18:41 à 18:50.
  Si le fichier session_cloud_hermes manque ou si la session est archivée (réponse ok:false), Hermes n'en crée pas :
  il le dit dans son rapport, la session intégratrice en fournit une.
- La consigne donnée à la session cloud contient toujours ces 3 lignes :
  1. « Travaille sur une branche claude/hermes-<nom court>, pousse-la et ouvre une PR vers main. Ne pousse jamais sur
     main. La PR se fusionne seule quand les barrières sont vertes (workflow Fusion automatique). Ne demande jamais
     « je fusionne ? » : personne ne répond. »
  2. « N'appelle jamais add_repo : le dépôt est déjà là. Si un dépôt manque, dis-le dans ton rapport et arrête. »
  3. « Chaque entrée de CHANGEMENTS.md cite "FOCUS point N" ; tout nouveau script sous roles/*/files ou templates est
     ajouté à ci/regles/pieces_depot.txt avec sa raison. »
- Hermes ne lance aucune tâche de dépôt qui chevauche le travail des sessions de Claude Duet : l'eau, le squelette,
  les pièces maison (TROU), la mise en service des modules, l'intégration (CI, fusion, .github/workflows). Ces tâches
  restent à elles ; Hermes les signale dans son rapport au lieu de les lancer.
- Tant que le lancement de sessions cloud est mis en pause (Ocyan 17/12 18:53Z, commande de reprise dans docs/RAPPELS.md),
  Hermes ne met aucune tâche en file : la pause passe avant cette règle.
- Le résultat est une PR fusionnée seule ; ansible-pull l'applique après les barrières de GitHub.
- Jamais de nouvelle session claude locale sur le VPS ou la tour pour ce travail. Sur le VPS, une seule session claude :
  celle de Hermes. Kanban : une seule tâche à la fois en local.
- Aucun jeton Claude dans les secrets GitHub : le cloud passe par l'abonnement claude.ai, pas par GitHub Actions.
- Preuve : etat/eau_top_vps.txt (processus claude locaux) et etat/eau.txt (VPS sous 25 %).


## Coordination par GitHub Issues : une issue par tâche, prise avant de toucher quoi que ce soit (Ocyan 17/12 19:05 UTC)

Ocyan : « Une issue par tâche. Avant de commencer, l'agent vérifie que personne n'est assigné, puis s'assigne avec le
label en-cours. Chaque PR est liée à son issue, donc on voit qui fait quoi. […] Une question pour toi devient un
commentaire avec le label question-ocyan, au lieu de rester bloquée dans une session. » Puis : « GO ».

Pour chaque session Claude Code (cloud ou locale) et pour Hermes, dépôt ocyanbrown-dot/empire-ia-gitops :
- **Avant de toucher quoi que ce soit** : trouver l'issue de la tâche. Toutes les sessions agissent sous le même compte
  GitHub, donc « personne n'est assigné » se lit par les étiquettes : une issue qui porte déjà `en-cours` et une étiquette
  `session:<autre>` appartient à l'autre session, on n'y touche pas. Sinon, la prendre : assignée, étiquettes
  `session:<nom>` et `en-cours`. Pas d'issue pour la tâche : la créer d'abord. Sessions : eau, squelette, pieces,
  modules, integration, hermes.
- **Chaque PR cite son issue dans son corps** : `Closes #N` quand la PR finit la tâche, `Refs #N` quand l'issue continue.
  La barrière « 0. Issue liée » refuse une PR sans issue liée, et la fusion automatique ne la prend pas.
- **Journal : un fichier par branche.** L'entrée de chaque PR va dans `changements.d/<branche sans « claude/ »>.md`
  (méthode des fragments de towncrier), jamais dans CHANGEMENTS.md, figé depuis le 17/12 19:21Z. La barrière
  « 0. Issue liée » refuse une PR qui touche CHANGEMENTS.md ou qui n'ajoute aucun fragment citant « FOCUS point N ».
  Pourquoi : tout le monde écrivait en haut du même fichier, chaque fusion mettait toutes les PR en conflit.
- **Une question pour Ocyan devient un commentaire sur l'issue**, et l'issue prend l'étiquette `question-ocyan`. On ne
  laisse jamais une question en attente dans une session. Quand Ocyan a répondu, on retire l'étiquette.
- **Bloqué** : étiquette `bloque` et un commentaire qui dit par quoi. **Fini** : la PR liée ferme l'issue ; une session
  qui lâche une tâche retire `en-cours`.
- Honcho et Graphiti restent la mémoire ; les issues sont la coordination (qui fait quoi), rien d'autre.
- Hermes lit et commente les issues par le serveur MCP officiel github/github-mcp-server (rôle coordination_github,
  entrée `github` de ses serveurs MCP), branché dès que le jeton posé par Ocyan est dans ~/.config/empire/github_token.
  Aucun jeton Claude dans GitHub.
- CODEOWNERS (.github/CODEOWNERS) dit quelle session touche quels dossiers. GitHub ne peut pas l'imposer ici (un seul
  compte, dépôt privé gratuit sans protection de branche) : c'est la règle ci-dessus qui l'impose.
- Preuve : etat/coordination.txt (chaque issue ouverte, sa session, en-cours, et le nombre de questions pour Ocyan).
- Beads (steveyegge/beads) seulement si GitHub s'avère trop lent pour réclamer les tâches.

## Preuve rouge puis vert sur tout changement de code (Ocyan 18/12 14:18Z et 14:19Z)

Ocyan : « je veux des vraies preuves… comment tu vas l'imposer dans le système pour de bon » ; « Gatus peut se tromper.
Il faut des preuves d'accomplissement ». Skills de Matt Pocock (mattpocock/skills, dans ~/empire-ia/skills/mattpocock
pour Hermes et .claude/skills pour les sessions) :
- Avant toute réparation : skill diagnosing-bugs, une commande qui passe au rouge sur le défaut, lancée avant toute
  hypothèse. Jamais de réparation sur une théorie.
- Puis skill tdd : un test pytest tests/test_*.py qui échoue sur main, puis le code qui le fait passer.
- La barrière 1 du dépôt (ci/preuve_rouge_vert.py) refuse toute PR qui change du code sans cette preuve. Quand Hermes
  confie une tâche de code à la session cloud, la consigne le dit.

