## 17/12 18:50Z : intégration, pièces ajoutées à ci/regles/pieces_depot.txt (règle F-05)
- roles/graphiti_tour/files/preuve_graphiti.py : client de preuve de la charte (niveau 5) qui parle au serveur MCP officiel
  de Graphiti ; aucun module officiel ne prouve qu'un fait remplacé revient invalide à la bonne date. Remplaçant visé :
  une sonde Gatus native le jour où Gatus sait appeler un outil MCP.
- roles/hermes_plugins (canari_final_kanban.py, flow_canari_garde.py, empire-garde-sortie/__init__.py) : livrés par le
  commit 7a23e01 juste après le relevé des pièces ; pièce maison déjà au registre (ligne 131), remplaçant décidé
  Guardrails AI (ligne 335), comme le dit l'entrée ADR 0013 plus bas.

## 17/12 : chaque règle d'Ocyan a son test en CI (lot-regles-tests, FOCUS point 4)
- Quoi : chaque règle de docs/FOCUS.md et docs/RAPPELS.md porte un identifiant ([F-00] à [F-11], [R-00] à [R-03]) ;
  aucun mot des règles n'a changé. docs/REGLES_TESTS.md dit, pour chaque identifiant, quel test la vérifie.
- Tests statiques (ci/regles/regles.py) : focus_par_lot (chaque nouvelle entrée de lot ici cite « FOCUS point N »),
  hermes_charge_focus_rappels, pieces_depot_listees (aucun nouveau script maison hors de ci/regles/pieces_depot.txt),
  retraits_suivis, charte_vue_par_tous ; Conftest : policy/hermes_vps (un rôle hermes* ne vise que le VPS), plus les
  politiques déjà là (registre, slo, eau).
- Règles d'exécution liées au vérificateur qui existe (sondes Gatus squelette, eau-vps-sous-25, eau-ecart,
  charte-chargee, zero-maison ; essais de compte_modules.py, squelette.py, eau_cause.py) : la CI vérifie qu'il est là.
- Sans test, dit en avertissement à chaque CI : F-07, F-11, R-02, R-03 (aucun vérificateur n'existe, aucun inventé).
- policy/regles (Conftest) refuse une règle sans identifiant, un identifiant sans test, un test introuvable.
- Chaque test a son échantillon volontairement fautif, fabriqué à chaque CI depuis une copie du dépôt : la CI exige
  qu'il soit refusé, donc aucun test ne peut être vert sans rien vérifier.
- Pourquoi (Ocyan 17/12 18:18Z) : une règle écrite en texte peut être oubliée par un agent ; une règle vérifiée par la CI
  ne peut être brisée par aucun commit. Tout passe par ci/verifs.sh conftest : le workflow ne change pas.

## 17/12 : Graphiti, mémoire temporelle des faits et des décisions, à côté de Honcho (rôle `graphiti_tour`, lot-graphiti, FOCUS point 6)
Décidé par : Ocyan 17/12 18:18Z. Focus : point 6 (module livré avec sa preuve de niveau 5) et point 3 (le lourd sur la tour).
- Quoi : Graphiti (getzep/graphiti, Apache-2.0) et son serveur MCP officiel (mcp_server du même dépôt), sur la tour, en
  deux conteneurs Docker lancés par compose : image officielle zepai/knowledge-graph-mcp 1.1.5-standalone (graphiti-core
  0.32.1) et falkordb/falkordb v4.24.1, figées par empreinte sha256. Honcho reste la mémoire des pairs ; Graphiti garde
  les faits datés : un fait remplacé n'est pas effacé, il est marqué invalide avec la date du remplacement (invalid_at).
- Pourquoi FalkorDB : c'est la base par défaut et conseillée du serveur MCP officiel, une seule base Redis légère
  (pas de JVM comme Neo4j). Kuzu, base embarquée, n'est pas proposée par le serveur MCP (seulement falkordb et neo4j dans
  sa configuration) et son dépôt est archivé : écartée. Le navigateur de FalkorDB (fonction officielle de l'image) reste
  allumé, sur 127.0.0.1:13000 de la tour (3000 est pris par Langfuse). Mot de passe FalkorDB généré une fois sur la tour
  (~/.config/empire/graphiti.env, 0600), jamais dans Git ; journal AOF allumé pour ne rien perdre entre deux instantanés.
- Pourquoi GLM flash par agentgateway : seul modèle permis pour l'extraction (jamais le gros modèle), aucun LLM sur le
  CPU de la tour. La tour joint la passerelle du VPS (127.0.0.1:5798) par un nouveau tunnel autossh glm-vers-tour
  (127.0.0.1:25798 sur la tour, host_vars/vps.yml), sans ouvrir la passerelle au maillage. Le serveur MCP est en réseau
  de l'hôte pour joindre ce tunnel, et n'écoute que sur 100.64.0.2:8020 (SERVER__HOST de l'image redit, sinon 0.0.0.0).
  structured_output_mode json_object (réglage officiel pour un point d'accès compatible OpenAI) ; SEMAPHORE_LIMIT 1, un
  épisode à la fois, pour ne pas faire de rafale sur le quota Ghost. Limite connue : le client OpenAI de Graphiti ne sait
  pas poser l'en-tête X-Porte-Appelant ; la passerelle est en mode permissive, ses appels passent donc sans nom d'appelant.
- Vecteurs : nomic-embed-text du conteneur honcho-ollama déjà en service (768 dimensions), adresse lue dans Docker à
  chaque passage (port publié, sinon adresse du conteneur) ; le rôle s'arrête en le disant si le modèle n'y est pas.
- Hermes : le serveur est donné à Hermes par HTTP (clé officielle url de mcp_servers, http://100.64.0.2:8020/mcp/), tous
  ses outils allumés, seulement si sa sonde /health répond à l'instant depuis le VPS ; sinon il est retiré de config.yaml
  (aucune session n'attend un serveur absent, leçon du lot 8b). À noter pour Ocyan : l'outil clear_graph (vide un groupe
  entier) est donc offert à Hermes ; l'éteindre demande sa décision (colonne « Options décidées OFF par Ocyan »).
- Preuve de travail (charte, niveau 5) : toutes les 6 h, preuve_graphiti.py (colle : client MCP officiel de l'image)
  vide le seul groupe canari-graphiti, écrit « Pivert travaille pour Alpha » daté T1, puis « Pivert a quitté Alpha, il
  travaille pour Beta » daté T2, et relit : vert seulement si le fait Alpha revient INVALIDE avec la date T2 (à un jour
  près), le fait Beta valide, et la recherche temporelle invalid_at_after retrouve le fait Alpha. Battement Gatus
  graphiti-preuve (7 h, rouge tout de suite avec la raison) ; sonde graphiti-sante (/health par le maillage). Coût : deux
  épisodes par passage sur GLM flash. Règles de jugement essayées sans réseau dans ci/verifs.sh (--tester).
- Fusion avec main : le test pieces_depot_listees a attrapé 5 scripts arrivés par les PR #5 et #7 sans ligne dans
  ci/regles/pieces_depot.txt. Ajoutés, car ils ne font que brancher des fonctions officielles : gate_heartbeat.sh et
  approfondissement_sujet.sh sont les entrées « script » et « --monitor-script » des tâches cron de Hermes (aucun module
  officiel ne connaît nos sondes), leurs deux essais tournent en CI, canari_prefect.py lance la file vide officielle de
  Prefect pour la charte (condition d). Remplaçant : les règles d'alerte de Prometheus quand Hermes saura les lire.
- Registre : ligne 364 (renumérotée à la fusion : 362 et 363 pris par le lot service 3 ; la fiche 360 du budget bascule n'a pas encore de ligne dans le registre, rien changé à ce sujet) ;
  fiche complète dans docs/SLO_MODULES.json (type garde, canari = le faux fait remplacé). Pas de fichier slo/ : la
  politique n'en exige pas pour un nouveau module, le vérificateur est la sonde externe Gatus comme pour restic.
- Renovate : nouveau motif « étiquette@sha256 » pour faire monter l'étiquette et l'empreinte d'une image ensemble ; le
  motif d'avant ignore désormais une valeur avec « @ » (aucune ne l'avait), pour ne pas compter deux fois la même image.
- Pièces listées (règle F-05) : roles/ansible_pull/files/passage_utile.sh et essai_passage_utile.sh, livrées par la session Eau. Raison : colle git de quelques lignes qui dit à ansible-pull si un play peut être sauté ; aucun module officiel d'ansible-pull ne fait ce tri par play. Successeur possible : le mode --only-if-changed d'ansible-pull, qui travaille sur tout le dépôt et non par play.
- Pièces listées (règle F-05) : roles/coordination_github/files/questions_ocyan.py et appel_mcp.py (lot coordination, Ocyan 17/12 19:05 « GO »). Raison : colle stdlib entre l'API de GitHub ou le github-mcp-server officiel et ntfy ; aucun module officiel ne pousse un commentaire d'issue étiquetée vers ntfy ni ne prouve qu'un serveur MCP répond. Successeur possible : le canal ntfy des notifications GitHub si Ocyan le préfère.
