# Journal des changements (quoi + pourquoi)

## 17/12 18:50Z : intégration, pièces ajoutées à ci/regles/pieces_depot.txt (règle F-05)
- roles/graphiti_tour/files/preuve_graphiti.py : client de preuve de la charte (niveau 5) qui parle au serveur MCP officiel
  de Graphiti ; aucun module officiel ne prouve qu'un fait remplacé revient invalide à la bonne date. Remplaçant visé :
  une sonde Gatus native le jour où Gatus sait appeler un outil MCP.
- roles/hermes_plugins (canari_final_kanban.py, flow_canari_garde.py, empire-garde-sortie/__init__.py) : livrés par le
  commit 7a23e01 juste après le relevé des pièces ; pièce maison déjà au registre (ligne 131), remplaçant décidé
  Guardrails AI (ligne 335), comme le dit l'entrée ADR 0013 plus bas.

## 17/12 19:20Z : eau, le passage root ne rejoue plus pour un commit qui ne touche aucun play root
- Mesuré : le passage root du VPS (essai à blanc + application, CPUQuota 20 %) a duré 19 min pour le commit 7a23e01
  (18:33 à 18:52 UTC), et il repart à chaque commit vert, soit toutes les 8 à 10 min aujourd'hui.
- Sur les 56 commits de main du 17/12, 36 ne touchaient aucun fichier des plays root. Ansible liste lui-même les rôles
  des plays root (--list-tasks) ; si aucun de leurs fichiers ni site.yml, l'inventaire, les variables, ansible.cfg ou
  requirements.yml n'a bougé depuis le dernier commit appliqué, le passage s'arrête là. Le passage complet des 6 h
  (dérive) n'est jamais sauté ; une liste illisible fait le passage complet.
- eau_cause : les services système terminés sont comptés par le cgroup system.slice (le journal système est fermé à
  godadmin, le passage root tombait dans « hors unités »), avec les minuteries parties ; « hors unités » détaillé en
  steal et interruptions ; guest compté une seule fois.

## 17/12 : lot-squelette-6, Hermes ne lance plus de sessions cloud jusqu'à tous les modules EN SERVICE (FOCUS point 1)
- Ocyan 17/12 18:53Z : « oui il fait chier ce qu'on essaye de faire. comment le faire arrêter? ». Mesuré : plus de 12
  sessions cloud lancées par Hermes sans coordination, 6 bloquées, travail en double, cartes d'accès au dépôt.
- `hermes_config` : `hermes_reglages.kanban.max_spawn: 0`, la pause officielle du répartiteur kanban de Hermes, relue à
  chaque passage (60 s) sans redémarrer la passerelle ; les ouvriers déjà lancés finissent. Passerelle, bascule
  Claude/GLM, heartbeat-ame, cron et règles chargées ne bougent pas.
- docs/RAPPELS.md [R-04] dit jusqu'à quand et la relance (max_spawn: 1 par commit). ci/verifs.sh refuse une relance tant
  que [R-04] est ouvert (PAUSE_KANBAN_OK). Ligne de docs/REGLES_TESTS.md quand ce tableau arrive (PR #8) :
  `| R-04 | motif:ci/verifs.sh:PAUSE_KANBAN_OK | exécution | la CI refuse max_spawn ≠ 0 tant que le rappel 4 est ouvert |`

## 17/12 : canari_final_kanban, 2e correctif (t_bd847f56, ADR 0013, FOCUS point 4)
- Python lu par `hermes --print-runtime-command` puis `import hermes_bootstrap` avant hermes_cli/agent (VPS 13:45 EST :
  « ModuleNotFoundError ruamel » dans le Python « tools ») ; `SANS_GATUS=1` respecté ; essai --tester étendu et ajouté à ci/verifs.sh.

## 17/12 : ansible-pull de nouveau à 0, commit hermes_plugins réparé, bilan du lot 9b en dernier (ADR 0014, FOCUS points 4 et 5)
- Cause (mesurée 13:39 ET, reproduite) : depuis 7a23e01, la tâche de commit de hermes_plugins sortait rc 1 sur les
  fichiers du canari sous `~/empire-ia/vole/` (dossier ignoré, fichier déjà suivi : check-ignore dit « pas ignoré »,
  git add refuse). Elle travaille maintenant depuis la racine du dépôt : suivi = `git add -u`, ignoré = laissé hors git.
- Le bilan rouge du lot 9b retirait le VPS, seul hôte du jeu, et Ansible arrêtait alors tout le passage (tour, sondes
  vérité, Nomad jamais joués ; deployment du canari garde-final-kanban jamais réenregistré). Il est dans un dernier
  jeu : tout est joué, puis le passage finit rouge en nommant les modules tombés.
- Hors de ce dépôt : gitops-horaire (gitleaks, sortie 3) attend le nom du fichier fautif lu dans son journal.

## 17/12 18:45Z : intégration, fusion automatique des PR de session
- Ocyan 17/12 18:32Z « il faut trouver une manière d'auto merge ». La fusion automatique native de GitHub est grisée
  (dépôt privé, compte gratuit) et la protection de branche aussi. Voie officielle qui reste : GitHub Actions.
- Barrières tournent maintenant aussi sur chaque PR vers main (déclencheur pull_request) ; le job 3 (valide) ne tourne
  que pour main.
- fusion_auto.yml : quand les Barrières d'une PR claude/project-thread-* finissent en vert et que sa tête est le commit
  testé, la PR est fusionnée par le jeton d'Actions, puis les Barrières sont relancées sur main (une fusion faite par
  ce jeton ne déclenche aucun workflow, règle de GitHub). Les sessions ne poussent plus sur main.

## 17/12 : plugin Hermes empire-garde-sortie versionné, canari horaire sans modèle du message final kanban (ADR 0013, FOCUS point 4)
- Le plugin (crochet officiel transform_llm_output, branche platform=kanban de t_b36a141d) était hors git : nouveau rôle
  hermes_plugins, qui le dépose octet pour octet dans ~/.hermes/plugins/empire-garde-sortie et le commite dans ~/.hermes.
- Flow Prefect garde-kanban-canari/horaire versionné, 2e contrôle canari_final_kanban.py : plugins chargés par
  discover_plugins, puis apply_llm_output_transform(platform=kanban) sur « Fait. CANARI-GARDE-FINAL », zéro appel de
  modèle (l'ancienne sonde ouvrait une vraie session). Deployment (ré)enregistré par ansible seulement s'il change.
- Gatus : garde-final-kanban (battement 2 h, rôle gatus_preuves) ; fiche SLO 361 (type garde) ; essai du canari sur un faux
  Hermes dans le rôle et dans Molecule.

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

## 17/12 18:20Z : intégration, fusion de lot-service-2 (Modules), du correctif Eau et de lot-squelette-3
- lot-service-2 : fiche Gatus complète, SLO de Gatus mesuré par Prometheus (slo/gatus.yaml), canari de panne injectée.
- Eau : conflit dans ci/verifs.sh résolu en gardant les deux essais (eau_cause, squelette, appels répétés).
- lot-squelette-3 : la voie de Hermes suit la garde Ghost et se réapplique dès que la bascule change (unité .path).
- Vérifié avant envoi : ansible-lint production 0 erreur, syntaxe, conftest 370 essais, budget_bascule, promtool verts.

## 17/12 : eau, la cause de la charge mesurée sur 30 min par systemd ; faits relevés une fois ; version de Prefect lue par uv
- Constat (etat/eau.txt, 12:20 à 12:48 EST) : VPS entre 35 et 95 % de CPU, tour entre 21 et 33 %. Un instantané ps ne dit
  pas qui pèse sur la durée. Nouveau relevé eau_cause.py (rôle eau_top, VPS et tour, toutes les 5 min) : comptabilité
  CPU de systemd par unité (CPUUsageNSec des unités en cours + message « unit resources » du journal pour les unités
  terminées), somme par groupe sur 30 min -> etat/eau_cause_vps.txt et eau_cause_tour.txt. Aucune mesure inventée.
- ansible.cfg : gathering smart + cache jsonfile 30 min ; chaque play relève seulement le sous-ensemble min (env, user,
  distribution, les seuls faits lus par les rôles). Avant : relevé complet des faits à chaque play de chaque passage.
- prefect_worker : version lue par « uv tool list » (métadonnées) au lieu de « prefect version » (importe tout Prefect,
  6 à 7 s de CPU, deux fois par passage et par machine).

## 17/12 : bascule_quota plafonné à 60 % de la semaine Ghost (ADR 0012, FOCUS points 2 et 5)
- Constat (porte.jsonl, 17/12 12:05 EST) : bascule_quota a pris 97,9 % de la semaine Ghost le 16/12 ; production et
  juges en 429 jusqu'au lun 21/12 06:00 EST.
- agentgateway (5798) : budgets par appelant posés par le rôle bascule_glm (budget_passerelle.yml) : bascule_quota
  9,2 M jetons par jour UTC et 74,85 M par 7 jours, refus 429 `budget_exceeded` ; les autres appelants passent.
  Preuve sur le vrai binaire avant de toucher la config, validation par agentgateway, redémarrage seulement si elle change.
- garde_ghost.py : coupure de bascule_quota à 60 % de la semaine (avant 95 %) et à 9,2 M jetons par jour (avant 32,94 $,
  ~160 M jetons) ; règles rejouées sans réseau à chaque passage (etat/essai_regles_garde.txt).
- Gatus : canari-budget-bascule (0 jeton) et budget-bascule-semaine ; fiche SLO 360 ; CI : preuve du budget.

## 17/12 : eau, apt relu au plus une fois par heure ; squelette, la porte ne compte plus que les vrais appels de modèle
- Mesure (etat/eau_top_vps.txt, 11:33) : en tête du CPU du VPS, les passages ansible eux-mêmes et un apt qui relit ses
  index (AnsiballZ_apt, méthodes https d'apt). Six rôles (atop, bpftune, falco, node_exporter, nomad, osquery) faisaient
  « update_cache: true » sans délai : apt update à chaque passage, sur les deux machines. Ajout de cache_valid_time 3600,
  et 0 (relecture immédiate) pour falco, nomad et osquery quand leur dépôt apt vient d'être posé.
- Squelette : appels_repetes.py ne compte plus que les appels d'inférence de la porte (champ « inference ») : un GET de
  quota ou de liste de modèles n'est pas un appel de modèle. Chaque groupe dit combien d'appels ont reçu une réponse
  (servis) et combien ont été arrêtés avant le modèle (garde, verrou, 429), son appelant, son rôle, son modèle, sa
  première et dernière heure. squelette.txt liste les 8 plus gros groupes : ce sont les prochains à transformer en code.

## 17/12 : un commit validé n'attend plus un passage complet de 28 min
- Mesure (etat/delais.txt) : 0c2c158 validé à 11:02, appliqué à 11:31 ; 1c9fe23 validé à 11:17, toujours pas appliqué
  par le passage rapide. Cause : le passage complet dure environ 28 min (plafonné à 20 % d'un processeur) et repartait
  toutes les 30 min d'horloge, donc il gardait le verrou presque tout le temps.
- Plafond CPUQuota=20 % remplacé par CPUWeight=20 + Nice=19 : même travail total, fait sur le processeur libre, les
  autres services passent toujours avant. La charge moyenne ne change pas, le passage finit plus tôt.
- Passage complet : 30 min après la fin du précédent (OnUnitInactiveSec), plus à heure fixe.
- Passage rapide : `flock -E 75` quand le verrou est pris ; delais.py n'écrit plus de ligne dans ce cas (deux lignes
  fausses du 17/12, commit 0c2c158 avec l'heure de f0c8d65, venaient d'une lecture du clone en pleine mise à jour).

## 17/12 : méthode Reel actuelle déclarée obsolète dans le focus
- docs/FOCUS.md (Ocyan 16:21) : aucun lot sur la chaîne Reel actuelle ; les modules en dormance la remplacent une fois
  EN SERVICE. Les verdicts restent des données.

## 17/12 : restic remplace backup-mirror (rôle `restic_sauvegarde`, focus point 5)
- Pourquoi : backup-mirror.sh (copie tour vers VPS de media-out et projects, 04:20) a été retiré le 17/12 sans
  remplaçant, et ne copiait déjà plus rien depuis le 13/12 09:31 UTC (logs/backup-mirror.log du VPS : disque du VPS
  plein pendant la copie de projects/graphrag/venv). Tout média produit depuis n'existe que sur la tour.
- roles/restic_sauvegarde (play de la tour, tag restic, dernier rôle du play) : la tour pousse vers un dépôt restic sur
  le VPS (backend sftp de restic, par le maillage 100.64.0.1). Clé SSH propre à la sauvegarde, qui n'ouvre que sftp sur
  le VPS (commande forcée dans authorized_keys) ; clé d'hôte du VPS lue sur le VPS, jamais acceptée à l'aveugle.
  Mot de passe du dépôt généré une fois, 0600 dans ~/.config/empire/restic.env, copie de secours 0600 sur le VPS
  (perdre la tour ne fait pas perdre le moyen de relire la sauvegarde), jamais dans Git. `restic init` seulement si le
  dépôt n'existe pas, et seulement si le VPS garde 15 Go de marge après la première copie (sinon Gatus rouge avec la
  raison place-vps-insuffisante). Première sauvegarde lancée tout de suite après la création du dépôt.
- Chaque jour 04:20 (service et minuterie systemd utilisateur, Nice 19, disque en tâche de fond) : restic backup de
  /mnt/hdd/media-out et des dossiers projects présents, sans venv, .venv, __pycache__, node_modules ni *.pyc (ils se
  refont et ce sont eux qui avaient rempli le VPS le 13/12) ; forget --prune (7 quotidiennes, 4 hebdo, 6 mensuelles) ;
  le dimanche, check --read-data-subset=5% (remplace la vérification sha256). Battement Gatus sauvegarde-restic
  (heartbeat 26 h) seulement si le dépôt montre un instantané de la tour daté d'après le début ; rouge tout de suite avec
  l'étape en échec sinon. Sonde déclarée côté VPS (services/gatus/conf.d/58-sauvegarde.yaml, commitée avec sa raison).
- docs/SLO_MODULES.json (268 restic) : fiche complète de la charte, sonde sauvegarde-restic. docs/PIECES_MAISON.md :
  backup-mirror pointe vers le rôle et la sonde.
- suivi_pieces.py : une sonde se rattache d'abord au module qui porte exactement ce nom (« sauvegarde-restic » contient
  « garde », la clé de GARDE CoVe, qui prenait la place de restic).
- Testé dans le bac à sable : binaire officiel restic 0.20.0 (somme vérifiée), vrai sshd avec la commande forcée, rôle
  appliqué pour de vrai puis rejoué (aucun changement hors jeton Gatus ajouté entre-temps), essai à blanc sur machine
  neuve, mot de passe restauré depuis la copie du VPS ; script rendu lancé pour de vrai (backup, forget, check, battement
  vert ; dépôt injoignable : battement rouge backup-code-1). Non testé ici : la minuterie systemd (pas de systemd
  utilisateur dans le bac à sable) et le premier vrai passage tour vers VPS.
## 17/12 : retraits suivis jusqu'au bout (FOCUS point 5), ADR 0011
- evolution-traits.service et .timer (exit 2, scripts/evolution.py supprimé par e13a8006 de ~/empire-ia) : arrêtés,
  désactivés, fichiers retirés par `modules_retires`. Remplaçant officiel (DSPy + GEPA, registre 261) pas installé :
  TROU calculé par suivi_pieces.py (section « Retraits faits par le dépôt » de docs/PIECES_MAISON.md).
- litellm-glm.service désactivé (conflit du port 5798 avec agentgateway, ADR 0009) ; agentgateway démarré et relancé
  quand le retrait libère le port (`modules_retires_remplacants_utilisateur`).
- Gatus : `l41-litellm-http` retirée du fichier écrit à la main, remplacée par `l41-agentgateway-http`
  (127.0.0.1:15021/healthz/ready, 51-passerelle.yaml).
- Un 429 de Ghost se lit « quota Ghost hebdo épuisé (429, reset <heure lue chez Ghost> ET) » : garde_ghost.py
  (garde-glm, ghost-quota-semaine, etat/ghost_quota.json), compte_modules.txt et gatus_rouges.txt. Plus « panne ».

## 17/12 : dérive mesurée sur le périmètre voulu ; état runtime commité par le rôle etat_runtime (kanban t_0946cf79)
- roles/derive lit config/derive_voulu.pathspec sur l'hôte (476 fichiers runtime comptés ce matin) et pousse le compte à Gatus (derive-empire-ia) ; roles/etat_runtime remplace etat_autocommit.sh (git + gitleaks, index privé, ADR 0010).

## 17/12 : rappel Eversell ; règle « aucune panne sans preuve mesurée »
- docs/RAPPELS.md : rappel 3 (Ocyan 16:09, REA Eversell, pas une priorité).
- docs/FOCUS.md : une panne ou une perte ne s'annonce qu'avec la preuve mesurée du travail manquant. Le tri du 17/12
  avait annoncé des ventes perdues parce que repondeur-mots-cles était arrêté, sans vérifier qu'Eversell fait ce travail
  ni qu'aucune vidéo n'était publiée.

## 17/12 : rappels d'Ocyan chargés par Hermes ; suivi des pièces maison remplacées ou TROU ; CI réparé
- docs/RAPPELS.md (Ocyan 15:41 « quand je dis rappelle toi en note sur le surtout dans hermes directement ») : chaque
  rappel, daté, avec ses mots. Chargé dans SOUL.md juste après le focus ; la sonde charte-chargee le vérifie.
- suivi_pieces.py (appelé par compte_modules.py à chaque passage) : etat/pieces_maison_suivi.md donne pour chaque pièce
  retirée qui tournait REMPLACÉE (remplaçant EN SERVICE selon la charte), RÉPOND ou TROU. Sert le point 5 du focus.
- outils/liens_roles.py : un lien de boucle (rôle verite, `{{ item.depot }}`) faisait échouer la barrière lint depuis
  b650740. Chaque élément de la boucle est maintenant rendu, et lychee vérifie le vrai lien de chaque archive.

## 17/12 : le focus d'Ocyan écrit et chargé partout ; lot vérité branché
- docs/FOCUS.md (Ocyan 15:22) : Hermes sur le VPS, squelette au maximum, eau + cloud d'Anthropic, charte comprise par
  tous, zéro maison sans trou, tous les modules EN SERVICE. Chargé en tête du bloc de règles de SOUL.md d'Hermes et des
  fichiers des agents (CLAUDE.md, AGENTS.md), avant la charte.
- Lot vérité (branche lot-verite, fusionnée) : Prometheus, Alertmanager, blackbox_exporter et règles Sloth sur la tour,
  sondes Gatus slo-* côté VPS. Testé dans le bac à sable avec les binaires officiels (promtool, amtool, blackbox
  --config.check, sloth validate et generate). Sert le point 6 du focus : chaque module a un vérificateur indépendant.

## 17/12 : rôle `verite` branché (Ocyan 14:20 « OUI AJOUTE MAIS MET LES EN SERVICE LIVE UP »)
- `site.yml` : `verite` ajouté au play de la tour (tag verite) : Prometheus 9095 (127.0.0.1 et maillage), Alertmanager 9093,
  blackbox_exporter 9115, règles Sloth compilées depuis slo/*.yaml, en unités systemd utilisateur, sans sudo.
- Nouveau play VPS après celui de la tour (tag verite) : sondes Gatus 57-verite.yaml (import_role, tasks_from gatus.yml).
  Placé après la tour pour que Prometheus tourne déjà quand Gatus commence à l'interroger.
- Sondes slo-* : la requête devient « 1 - (erreur > bool seuil) ». Testé : Alertmanager sans notification dans les
  5 dernières minutes (entre deux Watchdog) donne 0/0 = NaN, et l'ancienne forme « erreur <= bool seuil » le mettait rouge
  à tort. Une série absente (module mort) reste rouge.
- Testé dans le bac à sable avec les binaires officiels (empreintes identiques aux sha256sums.txt publiés) : promtool check
  config et check rules, amtool check-config (avec et sans ntfy), blackbox_exporter --config.check, sloth validate et
  generate (5 SLO, 75 règles) ; les trois services lancés avec les configs rendues, 10 groupes Sloth chargés, chaque sonde
  slo-* répond. Rôle joué sur le bac à sable jusqu'aux unités systemd (pas de systemd utilisateur ici), deuxième passage
  sans changement. Molecule non touché : les rôles propres à la tour n'y sont pas.

## 17/12 : moins d'attente entre un commit et la machine (Ocyan 15:11 « pk chaque étape prend autant de temps »)
- Mesuré sur GitHub : barrières 5,5 à 7,5 min par commit (Molecule 3,5 à 4,5 min, installation des collections 25 à 65 s
  dans chaque job, lint avant Molecule). Et surtout : chaque push annulait la passe en cours (cancel-in-progress), si bien
  que 64bb3c8, 6128cc0, badedbb et 6013125 ont tous été annulés ; « valide » est restée sur 9cdfd37 de 14:48 à après 15:12.
- Barrières : plus d'annulation (une passe à la fois, la plus récente attend), lint et Molecule en même temps, collections
  en cache (actions/cache, clé requirements.yml). Gain attendu : environ 2 min par commit, et plus aucun commit perdu.
- La 3e barrière note sur le commit (git notes, ref ci) le début des barrières, la durée du lint et de Molecule et l'heure
  où valide a avancé. Après chaque passage, delais.py écrit etat/delais.txt : créé, attente, barrières, valide, appliqué, total.

## 17/12 : preuve du squelette (Ocyan 13:20 « je veux plus d'appels, c'est du code maintenant »)
- `production_flux` : squelette.py compte, dans les journaux des modules déjà là, les appels de modèle par jour (sessions
  Hermes dont cron, porte, Langfuse) et ce qui est déjà du code : tâches cron d'Hermes en `--no-agent` (option officielle),
  gardes `--monitor-script` (modèle seulement si changement), exécutions « muscle » servies par le cache Prefect INPUTS
  (API officielle /task_runs/count, état Cached). Il liste les tâches Hermes qui appellent encore le modèle à chaque passage :
  ce sont les appels répétés à transformer. Écrit etat/squelette.txt et .json, sonde Gatus « squelette » (verte seulement
  quand il ne reste rien à transformer). Lancé à chaque passage et chaque heure par une tâche Hermes sans modèle.

## 17/12 : le passage part dès qu'un commit est vert (Ocyan 14:52 « dès que le output sort on envoie le prochain »)
- `ansible_pull` : nouveau minuteur `empire-gitops-rapide` chaque minute, `ansible-pull --only-if-changed` (option officielle :
  ne lance le playbook que si la branche valide a bougé). Un verrou `flock` empêche deux passages en même temps ; le passage
  complet attend le verrou au lieu de se chevaucher. Le minuteur de 30 min reste comme filet.
- Preuve : etat/rythme.txt, une ligne par commit appliqué, « commit X appliqué N s après sa création (barrières GitHub
  comprises) », puis compte_modules.py relancé pour que vrai_compte.txt suive. Les barrières CI (environ 8 min) restent le
  plus gros du délai.
- `gitops_racine` : la partie root regarde aussi chaque minute (elle sort déjà sur « rien de neuf » si le commit n'a pas bougé).

## 17/12 : couper la charge des deux machines (eau 09:32 : tour 99,9 %, VPS 97,1 %)
- `langfuse_tour` (tour) : ClickHouse de Langfuse à 82 % de CPU. Réglages officiels de ClickHouse pour petite machine dans le
  clickhouse-sobre.xml que la surcouche monte déjà (4 fusions au lieu de 16, caches réduits, 15 journaux système coupés,
  query_log et part_log 3 jours). Compose officiel de Langfuse non touché. Si ClickHouse ne répond plus au ping après le
  redémarrage, l'ancien fichier est remis et ClickHouse relancé (block/rescue).
- `eau_top` (VPS et tour) : ps avec la ligne de commande à chaque passage, dans etat/eau_top_<machine>.txt, pour savoir
  quel python3, quel node et quelle session claude mangent le VPS avant de couper ou déplacer.

## 17/12 : charte des statuts appliquée partout, et le passage complet ne s'arrête plus sur une unité déjà retirée
- Reprise 09:37 (resume_reprise.txt) : VPS ok=31 failed=1. Cause : `modules_retires` voulait arrêter `mem0-memoire.service`,
  dont le fichier d'unité n'existe plus (retiré par zéro maison) ; systemd_service échoue sur une unité introuvable et,
  le VPS étant seul dans le premier play, tout le reste du passage n'a pas tourné (empire-eau, models-dev, empire-preuves,
  empire-garde-ghost pas recréés, tour pas atteinte). Réparation : lire LoadState d'abord, ne toucher qu'aux unités
  connues (une unité absente est déjà « arrêtée et désactivée »). Molecule converge avec une unité absente pour l'attraper.
- Ocyan 17/12 14:34 UTC : « la charte des status de modules soit écrite, vue par tout le monde, comprise et appliquée ».
  `docs/CHARTE_STATUTS.md` (source unique) ; dans SOUL.md de Hermes (avec les règles de production), dans
  ~/duet/CLAUDE.md et ~/empire-ia/AGENTS.md (blockinfile), et CLAUDE.md + AGENTS.md à la racine du dépôt.
  Sonde Gatus `charte-chargee` : verte seulement si SOUL.md contient la charte du dépôt.
- Conftest 0.71.0 (open-policy-agent/conftest, empreinte vérifiée) en CI : `policy/slo` refuse une fiche SLO incomplète
  (13 champs, vérificateur = le module ou Hermes, garde/secours/événementiel sans canari) ; `policy/registre` refuse
  tout statut ou niveau écrit à la main dans docs/SLO_MODULES.json.
- `compte_modules.py` : niveau 5 exige la fiche complète, le SLO tenu et le canari traité (sauf cadencé) ;
  vrai_compte.txt parle au format de la charte « module : NIVEAU (preuve, heure) ».
- `slo/` : 5 objectifs OpenSLO (eau, Prometheus, blackbox, Sloth, Alertmanager) avec la fiche complète ;
  lignes 355 à 359 du registre et de SLO_MODULES.json (lot vérité, Ocyan 14:20 « MET LES EN SERVICE LIVE UP »).

## 17/12 : lot « auto », ansible-pull de nouveau automatique, compte des modules après chaque passage
- Ocyan 17/12 13:20 UTC : « l'installation complète de tous les modules AU COMPLET » ; 13:53 : « est-ce que l'auto
  construction, l'auto guérison et l'auto eau est enclenché? ». Réponse vraie au moment du lot : non (minuteries en pause).
- `ansible_pull` : `gitops_application_auto: true` ; après chaque passage, `compte_modules.py` (ExecStopPost) écrit
  `etat/compte_modules.txt` (EN SERVICE / PAS EN SERVICE par sonde Gatus) et envoie le compte sur ntfy quand il change.
- `gitops_racine` : `gitops_racine_auto: true` ; la minuterie root repart au premier passage avec sudo.
- Bloc `amorcage/lot_auto.sh` : top 5 s sur le VPS et la tour (ce qui mange le CPU), remise en route, premier compte.

## 17/12 : lot « eau », chaque machine au même % de sa capacité, VPS sous 25 %
- Ocyan 17/12 13:22 UTC : « donc l'eau en priorité ». Cause de la charge du VPS lue avant d'écrire : une boucle maison
  (alarme-file-gelee relance le dépileur chaque minute quand admission.py refuse pour cause de charge, environ 20 refus
  par minute), environ 80 minuteries maison qui lancent du Python chaque minute, et le conteneur G0DM0D3 (pas inscrit
  au registre) à 97 % d'un cœur au lot 5.
- `prefect_worker` : un seul pool `eau`, chaque worker écoute la file à son nom et la file `commun` (`--work-queue`,
  option officielle de Prefect). Les anciens pools `vps` et `tour` restent dans Prefect, vides (rien supprimé).
- `production_flux` : déploiements `etape/<file>` sur le pool `eau` (la tour pose aussi `etape/commun`), carte des
  ressources avec pool, file et worker de chaque machine, le flux compte seulement le worker de la machine.
- `gatus_preuves` : `prefect-worker-vps` et `prefect-worker-tour` lisent l'état de leur file (READY = son worker l'écoute).
- Rôle `eau` (nouveau, colle seulement) : `eau_mesure.py` lit node_exporter deux fois, écrit `etat/eau.txt`, `eau.json`,
  l'historique, et pousse `eau-vps-sous-25` et `eau-ecart` ; minuterie 2 min, Nice 19 ; sondes dans `conf.d/55-eau.yaml`.
- Bloc `amorcage/lot_eau.sh` : pose, preuve Prefect, Nomad spread, cause de la charge unité par unité (`etat/eau_cause.txt`).

## 17/12 13:00 UTC : lot 10d, la chaîne des Reels a enfin un chef d'orchestre et quelqu'un qui le lance
- Cause racine de la production nulle : les modules existaient mais rien ne les appelait. Ocyan 17/12 02:05 :
  « c'est qui bordel… où est cette personne? ». Réponse posée : Hermes lance, Prefect orchestre, Gatus prouve.
- `docs/PLAN_PRODUCTION.md` → `etat/plan_production.md` : lu d'abord par Hermes et par chaque lot.
- Rôle `production_flux` : flux Prefect « reel » (une tâche par appel de module, 10 étapes, une sonde Gatus par étape,
  `reel-bout-en-bout`), 3 muscles seulement (texte, juge, DM) avec `cache_policy=INPUTS`, réserve de calcul unique
  (VPS, tour, portables, Claude, RunPod) placée par la règle « eau », RunPod payant toujours en dernier et sur OK d'Ocyan.
  Déploiements `etape/vps` et `etape/tour` faits par chaque machine.
- Hermes : cron `chaine-reel-lancer` 05:30 heure de Sherbrooke (script, sans modèle) ; cron `chaine-reel-reparer`
  toutes les 30 min, le modèle ne se réveille que si les étapes rouges changent, il ouvre la réparation lui-même.
- `controle_visages.py` (MediaPipe) : donne à Remotion la bande centrée hors visages et refuse un rendu dont le texte
  couvre un visage (sonde `reel-texte-hors-visages`). Règle d'Ocyan 17/12 02:05 sur le Reel Grace 16/12 REEL_2.
- Ce NON est gardé par GitOps : `etat/paroles_ocyan.json`, ajouté aux motifs de `verdict_ocyan.json`, lu par le juge.
- `appels_repetes.py` : appels au modèle vus 2 fois ou plus en 7 jours (Langfuse + empreinte de la porte), chacun
  devient du code (sonde `reel-appels-repetes`).
- Rien de maison du PC (garde-cout.ps1, registre-publie.py, outils du QG) : remplacés par la garde GLM + agentgateway
  + plafond de dépense Prefect, et NocoDB + sync_publie_graph.py.

## 17/12 01:35 UTC : retour aux blocs collés, application automatique en pause
- Ocyan 01:25 UTC : « je veux recommencer à coller les blocs dans le terminal… je dois savoir tout ce qui se passe ».
- `gitops_application_auto: false` et `gitops_racine_auto: false` : minuteries ansible-pull et root arrêtées et désactivées
  sur le VPS et la tour, unités gardées. Rien ne s'applique sans un bloc collé.
- `amorcage/lot10a.sh` : met la pause tout de suite (sudo une fois) et affiche tout ce qui a été posé depuis le lot 9b4,
  ce qui attend dans le dépôt, les sondes rouges, la bascule, la garde, le quota Ghost et le bilan de 07:00.

## 17/12 01:20 UTC : garde GLM réparée à la racine et quota Ghost en direct
- Avant : la garde vivait dans LiteLLM, arrêté le 16/12, et ne comptait plus rien (521 appels vus contre 1 142 servis).
- Après : `garde_ghost.py`, chaque minute (minuterie utilisateur `empire-garde-ghost`), compte les mêmes appels que le
  journal de la porte au prix du flash. Au plafond du jour ou à 95 % de la semaine Ghost : coupure nette de
  `bascule_quota` (fichier `etat/garde_glm_coupure.json`, appliqué par `bascule_glm.py`) et alerte ntfy immédiate.
- Quota Ghost lu en direct sur `5799/ghost/v1/usage` : `etat/ghost_quota.json`, sonde Gatus `ghost-quota-semaine`
  (rouge à 95 % ou illisible), alertes ntfy à 80 et 95 %. Sonde `garde-glm` rouge quand la coupure tient.
- Essai synthétique une fois au déploiement (`etat/essai_garde_glm.txt`), avec une vraie alerte ntfy marquée ESSAI.
- Correctif : les commandes du rôle `bascule_glm` sautent en mode check (Molecule check échouait sur 815a2cf).

## 17/12 01:10 UTC : la bascule GLM ne se pose plus à l'aveugle et retombe seule au reset

- Cause de l'incident (semaine Ghost vide, -0,03 $) : bascule_glm.py gardait « l'état précédent » quand la mesure du quota Claude était périmée ou illisible. Posé le 15/12 à 14:44, le drapeau n'avait aucune date de reset notée, et après le reset budget_energie.py ne rend plus de %, donc il serait resté posé sans fin. Pendant ce temps Hermes et les ouvriers passaient tout par GLM.
- Nouvelle règle (Ocyan, 17/12) : la bascule ne se pose que sur une lecture live et datée, soit une mesure directe de moins de 20 min, soit un vrai refus 429 d'Anthropic, valable seulement jusqu'à son reset. Une estimation n'est jamais une lecture. Sans lecture : pas de bascule. Au reset noté, le drapeau tombe même sans nouvelle mesure.
- Le script vient maintenant du dépôt (rôle bascule_glm, ancienne copie gardée). Essai à blanc à chaque passage (10 cas + projection au reset sur les vrais fichiers), écrit dans etat/essai_bascule_7h.txt, rouge si une règle casse. Molecule le refait.
- La fiche de bascule_quota (claude-empire) suit le drapeau : « arret » repasse à « abonnement » quand il tombe.
- Hermes : son modèle n'est plus figé à glm dans host_vars ; hermes_config le prend sur la même règle à chaque passage. La valeur Claude est celle d'avant la bascule (claude-subscription-directsdk-experimental, opus).
- Nouveaux relevés : etat/glm_consommation_semaine.txt (qui a consommé GLM : appelants, rôles, heures, plus gros appels, corps répétés, sessions de Hermes) et etat/pret_7h.txt.

## 17/12 00:35 UTC : un téléchargement lent ne fait plus tomber un passage

- Molecule a échoué sur d55739c parce que GitHub a mis plus de 10 s à servir le binaire d'onWatch (délai par défaut d'Ansible, aucune reprise). La même chose pouvait arriver sur le VPS ou la tour à n'importe quel passage.
- Tous les téléchargements (get_url, win_get_url) attendent maintenant jusqu'à 60 s, et chaque téléchargement, dépôt apt et installation apt reprend jusqu'à 5 fois, 15 s d'écart. Une vraie erreur (paquet introuvable, somme fausse) échoue toujours, seulement après les reprises.

## 17/12 00:25 UTC : Falco dit qui a lancé chaque alerte

- Chaque alerte Falco porte maintenant la lignée du programme (parent, grand-parent, arrière-grand-parent) et la commande du parent (`append_output` officiel de Falco, champs JSON seulement). Le bilan toutes les 5 min les écrit, secrets masqués. But : trouver la cause des 24 lectures de /etc/shadow par python3.12 et des exécutions depuis /dev/shm vues sur le VPS, au lieu de deviner.
- Python qui écrit son cache compilé dans un `__pycache__` de ~/.local/bin (claude-empire à chaque lancement) n'est plus une alerte. Tout autre programme qui y écrit le reste.
- Pour chaque battement de minuterie rouge dans Gatus, gatus_rouges.txt ajoute l'état de la minuterie, le résultat du dernier passage et ses dernières erreurs, secrets masqués.

## 17/12 00:10 UTC : relevé de l'installation de Gatus et ntfy avant l'alerte directe
- Préparation du lot 9b5 (alerte de Gatus droit au téléphone par ntfy, en plus du relais) : le rôle gatus_preuves écrit
  etat/releve_gatus_ntfy.txt (conteneurs, montages, noms des variables, réglages d'accès de ntfy), sans aucune valeur secrète.

## 17/12 00:00 UTC : la raison de chaque rouge Gatus écrite en clair
- Certaines sondes rouges (transaction-glm) n'ont aucun message : c'est une condition qui échoue (réponse sans PONG,
  délai), invisible de l'extérieur. Le script des preuves (toutes les 5 min) écrit maintenant etat/gatus_rouges.txt :
  pour chaque rouge, la condition en échec, le statut, la durée et l'erreur. Lu directement, sans rien demander à Ocyan.

## 16/12 23:55 UTC : dépense GLM comptée 15 fois trop cher, table des prix remise
- Constat : etat/budget_glm.json affichait 195,90 $ de GLM le 16/12 (journal de la porte, bascule_quota 195,61 $ en 1 142 appels),
  alors que le proxy comptait 5,73 $ pour le même appelant.
- Cause : le lot 8c (« GLM toujours flash ») a remplacé partout glm-5-3-uncensored par glm-5-3-flash-uncensored, y compris
  la clé du gros modèle dans config/budget_glm.json. La table avait deux clés flash ; JSON garde la dernière (3 $ / 5 $), donc
  chaque appel flash était compté au prix du gros modèle. Le contrôle du lot (json.tool) accepte les clés en double.
- Correction : rôle budget_glm qui remet la table (flash 0,20 $ / 0,80 $, gros modèle 3 $ / 5 $) et refuse désormais toute
  clé en double dans config/*.json. Molecule part de la table cassée du lot 8c et vérifie qu'elle est réparée.
- Le relevé horaire (suivi_budget_glm.py) recalcule toute la journée au prochain passage avec les bons prix.

## 16/12 23:40 UTC : Falco sans fausse alerte, avec la raison en clair et le retour au vert
- Cause des 2 rouges Falco (bilan du lot 9b4, tour, 3 h : 5 598 alertes) : 5 578 lectures de /etc/shadow par pg_isready
  (test de santé d'un conteneur Postgres, dans le /etc du conteneur) ; écritures des crochets NVIDIA dans le /etc de chaque
  conteneur qui démarre ; runc qui se recopie en mémoire au démarrage d'un conteneur (protection officielle CVE-2019-5736) ;
  et Ansible plus reconnu depuis le pipelining (la commande ne contient plus "/.ansible/tmp/").
- Correction à la source, rien d'éteint : règles d'Empire IA limitées aux fichiers de l'hôte (ce qu'aide garde) ; Ansible
  reconnu par son ancêtre ou son BECOME-SUCCESS ; exceptions précises par les points d'extension officiels de falcosecurity/rules.
- Nouveau bilan root toutes les 5 min : détail des 3 dernières heures dans etat/falco_bilan_<hôte>.txt, raison en clair dans
  Gatus, vert remis quand plus rien n'arrive (falcosidekick ne savait que mettre le rouge), battement 20 min.
- Si Falco refuse un jour une règle, l'ancienne est remise tout de suite. Molecule installe le vrai Falco et charge toutes les règles.
- Réconciliation root : plus de passage Ansible complet si valide n'a pas bougé (sauf toutes les 6 h contre les retouches à la
  main). Le premier passage du VPS avait pris 21 min.

## 16/12 22:45 UTC : réconciliation root, plus de mot de passe sudo à chaque lot
- Rôle gitops_racine (registre 354) : minuterie systemd de root sur le VPS et la tour, toutes les 30 min, décalée de 15 min
  sur celle de godadmin. Même modèle qu'ansible-pull, avec des contrôles en plus : branche valide seulement, commit présent dans
  main et jamais en recul, verrou contre deux passages, essai à blanc propre sinon rien, alerte Gatus (puis ntfy) en cas d'échec
  ou sans passage réussi depuis 75 min. Résumé dans etat/resume_gitops_racine_vps.txt.
- ansible-core 2.21.7 et ses 8 dépendances figés avec empreintes sha256 (--require-hashes) ; clé GitHub épinglée, jamais
  acceptée à l'aveugle (Molecule la compare à celle que GitHub présente vraiment).
- Installée par le lot 9b4 avec le mot de passe tapé une dernière fois dans la fenêtre du VPS.
- Limite connue : GitHub Free ne protège pas une branche d'un dépôt privé. Les machines refusent donc elles-mêmes un commit de
  valide absent de main ou en recul ; un commit poussé directement dans main ET valide ne serait pas arrêté par elles.

## 16/12 22:20 UTC : lot 9b4, chaque reste du 9b3 réglé à la source
- models.dev : le routeur visait claude-sonnet-4-5 écrit en dur. Il lit le plus récent de chaque famille, comme les alias de
  Claude Code ; le modèle retenu est écrit dans etat/prix_modelsdev_choix.json. Avec ses 3 prix, LiteLLM part (16:25, 19:21).
- Essai à blanc honnête : l'assertion de version de Prefect ne tourne plus à blanc ; à blanc, on vérifie que l'installation est
  prévue. Le lot s'arrête maintenant aussi sur une erreur ignorée.
- aide : sha512 seul au lieu de 10 empreintes par fichier (tous les autres contrôles gardés), posé seulement si la copie de
  la config le prouve.
- Le lot compte les vraies alertes Falco de la tour, cherche la source du quota GLM chez thesapientdirective (Ocyan 22:02),
  et mesure si la limite de processeur levée chez Hostinger (Ocyan 22:04) est effective.
- Barrière 1 : les dépôts apt vérifiés par apt sur Ubuntu 24.04, paquet compris (lychee signalait à tort le dépôt d'osquery).
- Registre : 349 à 353 décidés par Ocyan (21:59 « je dis oui! », 22:04 « OK pour tout ») : ventes Amazon Associates,
  healthchecks.io, CrowdSec, journaux et disques dans Netdata.

## 16/12 22:00 UTC : liens vérifiés avant les machines, Conftest décidé
- Ocyan 21:45 « on ne veut pas d'erreurs du tout » : chaque lien que les rôles téléchargent (15 aujourd'hui, variables remplacées
  par leur vraie valeur, dépôts apt par leur fichier Release) est vérifié par lychee (lycheeverse/lychee, ★4 210) dans la barrière 1.
- onWatch : le binaire est vérifié par l'empreinte publiée avec chaque version (SHA256SUMS), comme jq, falcosidekick et les outils.
- Registre : Conftest (158) passe à DÉCIDÉ (Ocyan 21:45 « Je veux tout en service avec toutes les fonctionnalités en service ») ;
  nouvelle colonne « Options décidées OFF par Ocyan », vide : seuls ses mots la remplissent. ntfy (74), healthchecks (346),
  lychee (347), Prefect Automations (348) DÉCIDÉS ; étoiles revérifiées le 16/12 21:50 (Molecule 4 177, ansible-lint 3 944).

## 16/12 21:40 UTC : barrières obligatoires et lot 9b3
- Nom officiel des erreurs du jour : dérive de configuration et changements non testés. Réparation : 3 barrières avant que rien
  n'atteigne une machine (Ocyan 20:35 « okay pour molecule », 21:03 « OKAY a tout »).
  1. ansible-lint (ansible/ansible-lint) en profil production + syntaxe ; les 73 défauts existants sont réparés, pas masqués.
  2. Molecule (ansible/molecule) sur Ubuntu 24.04 avec le même ansible-core que le VPS (2.21.7) : essai à blanc, application,
     2e application sans aucun changement (idempotence), puis les sondes de Gatus rejouées (l42, onWatch, models.dev, uv, Prefect).
  3. Essai à blanc --check --diff sur les vraies machines au début de chaque lot ; un échec arrête le lot avant tout changement.
  Si 1 et 2 sont verts, GitHub avance la branche « valide ». La minuterie ansible-pull et les lots ne lisent plus que « valide ».
- Un module en échec n'arrête plus les autres : chaque module du lot 9b est isolé (block/rescue), le jeu finit rouge en les nommant.
  Cause du lot 9b2 : le lien d'onWatch en 404 a empêché models.dev, les preuves Gatus et Prefect (donc uv) de tourner.
- onWatch : v2.15.1 n'existe pas, v2.15.0 est la dernière publiée (proxy Go). Molecule télécharge le binaire : un lien mort casse le CI.
- aide : passe après tout le reste (priorité la plus basse, plafond 20 % d'un cœur), sans vérifier un seul chemin de moins.
- Registre : 344 Molecule et 345 ansible-lint (Ocyan 20:35) ; correction de la ligne 340 (décision masquée par une autre règle).
- Lot 9b3 : vraie mesure de la charge (vmstat avec le temps volé, top sur 10 s, systemd-cgtop, atop sur la dernière heure),
  vrai fournisseur de GLM lu dans /opt/porte, puis uv, Prefect, models.dev, preuves Gatus, essai Falco de bout en bout.

## 16/12 20:45 UTC : lot 9b2, les 3 échecs du lot 9b réparés à leur cause (rien supprimé)
- Prefect (VPS) : uv n'avait jamais été installé sur le VPS ; le rôle ne faisait que vérifier et son échec arrêtait tout le jeu du VPS
  (onWatch, models.dev, preuves Gatus, Nomad spread jamais lancés, et la minuterie ansible-pull retombait dessus toutes les 30 min).
  Le rôle installe maintenant uv 0.13.16 (paquet PyPI officiel, suivi par Renovate) dans son venv puis Prefect 3.9.8, et passe en dernier.
- aide : le binaire d'Ubuntu n'a pas de config par défaut (« missing configuration », code 17) ; chaque appel nomme /etc/aide/aide.conf.
- node_exporter : écoute sur 127.0.0.1 ET sur le maillage (la sonde l42 lit 127.0.0.1:9100), jamais sur l'IP publique.
- Lot 9b2 : lit aussi la vraie sortie de GLM sur le processus de la porte 5799 (noms seulement) et mesure la charge processus par processus.

## 16/12 20:06 UTC : Open WebUI retiré du registre (ligne 340)
- Ocyan 20:05 « oui » : Hermes Desktop (ligne 341) fait déjà la voix. Open WebUI n'avait jamais été installé ; il sort du lot 9c.

## 16/12 20:05 UTC : registre 341 à 343 (Ocyan 19:59 « vas y!. tu as mon OK »)
- Hermes Desktop + Webapp : ta seule app (écrit et voix), tes couleurs par ses thèmes officiels, sans thème de la communauté.
- Glance (+ widgets Gatus et Beszel) : écran d'état dans le panneau de droite, verre dépoli par sa config officielle. Beszel : charge de chaque appareil.
- Prévus au lot 9c. À vérifier : Hermes v0.23 ou plus sur le VPS, et que le panneau de droite accepte Glance.

## 16/12 20:40 UTC : lot 8h fini (vert), lot 9b écrit (sudo une seule fois)
- Lot 8h : protection système de C: active, point de restauration créé et vérifié.
- Lot 9b, accords d'Ocyan 18:53 « GÉNIAL JE VEUX TOUT » et 19:21 « OUI À TOUT » :
  - Falco (modern_ebpf, port 8767 car 8765 est le connecteur) + falcosidekick 2.x vérifié par sa somme : règles d'Empire IA (écritures dans /etc, programmes, /boot, ~/.ssh, ~/.local/bin, unités), écritures d'Ansible et des paquets exclues ; alerte vers Gatus (tour par le tunnel gatus-vers-tour). Vraie alerte de test de bout en bout, puis remise au vert.
  - bpftune (seulement si la version d'Ubuntu le propose), atop une photo par minute 28 jours + atopacct, node_exporter sur le maillage seulement (100.64.0.x:9100), osquery (VPS et tour).
  - aide resserré : ~/empire-ia, ~/.hermes (Git + dérive), ~/.npm, ~/.cache, ~/.local/share, ~/.local/state sortis ; preuve aide --path-check avant et après sur 16 chemins témoins ; base remise à jour après chaque passage (COPYNEWDB=yes), rien de filtré ; preuve écrite par le service lui-même après chaque passage.
  - onWatch v2.15.1 (127.0.0.1:9211, maison séparée, jamais le jeton Claude), démarré seulement si une clé Z.ai existe sur le VPS.
  - Prefect pull : worker VPS (pool vps, 1 tâche) et tour (4 tâches), résultats gardés par défaut (cache). Nomad : ordonnanceur en spread.
  - models.dev relu chaque jour (minuterie jusqu'au lot 9c) ; le routeur de modèles y lit ses prix ; LiteLLM supprimé en entier seulement si le routeur a ses 3 prix et qu'aucune référence active ne reste, après archive vérifiée dans ~/sauvegardes.
  - Gatus : sonde « vivant » + battement « a produit » pour chaque module (script empire-preuves toutes les 5 min). Renovate s'ajoute quand un jeton GitHub en lecture seule est posé dans ~/.config/empire/github_lecture.token.
  - La minuterie ansible-pull n'applique ces rôles qu'après le passage du lot (fichier etat/lot9b_fait), pour ne pas faire sonner Gatus avant.

## 16/12 19:50 UTC : registre 336 à 340 (Ocyan 19:31 « OKAY. prend le meilleure »)
- Veille IA : Horizon (Thysrael/Horizon) sur la tour toutes les 4 h, avec RSSHub et changedetection.io ; filtre de règles et mémoire des liens vus avant tout appel GLM flash.
- Pilotage du portable : Claude Desktop avec l'utilisation de l'ordinateur (+ Windows-MCP) ; voix vers Hermes par Open WebUI. Agent S n'est pas retenu (son app fait tourner Claude Code ou Codex, pas Agent S3).

## 16/12 19:45 UTC : lot 8g fini, lot 8h (restauration du système du portable)
- Lot 8g, preuve : 0 refus de mdnsNSP en 15 min contre 37 l'heure d'avant ; 0 entrée Bonjour au catalogue ; ELITEBOOK840G8.local résolu avant et après ; service Bonjour en marche. Point de restauration non créé : « service désactivé ».
- Lot 8h (rôle portable_windows, restauration.yml, tag restauration) : lit l'état de VSS, swprv, SDRSVC, la stratégie de groupe, l'événement 7040 (qui a changé le démarrage, quand) ; sans stratégie, remet VSS et swprv en manuel (réglage d'origine), active la protection de C:, plafond 5 %, crée un point s'il n'y en a aucun de moins de 7 jours, et le vérifie.

## 16/12 19:35 UTC : registre 326 à 335
- 326 à 330 (Ocyan 18:53 « GÉNIAL JE VEUX TOUT ») : onWatch, Falco + falcosidekick, Prefect pull, cache Prefect, bpftune.
- 331 à 334 (Ocyan 19:21 « OUI À TOUT ») : atop + atopacctd, node_exporter, models.dev (fin complète de LiteLLM), 2e vérification Gatus « a-t-il produit quelque chose ».
- 335 (Ocyan 19:14) : Guardrails AI remplace la GARDE r25, plugin Hermes maison du 14/12 (regex dans ~/empire-ia/vole/garde_sortie) ; la ligne 131 pointe vers 335. L'ancienne cible (filtre de contenu de LiteLLM) n'a plus de sens, LiteLLM part.

## 16/12 19:30 UTC : Renovate, deux défauts réparés
- Constat : Renovate travaille depuis 19:00 (PR d'accueil fermée seule à 19:02 parce que renovate.json était déjà dans main, tableau ouvert à 19:02). Le diagnostic « mode silencieux » de 19:01 était faux : la vérification est passée juste avant son premier passage. Le réglage « mode: full » reste, comme garde si le portail repasse en silencieux.
- Défaut 1, « Config Migration Needed » : dependencyDashboardTitle est l'ancienne forme ; passé à dependencyDashboard { enabled, title } (forme que donne renovate-config-validator --strict, Renovate 45.39.1).
- Défaut 2, 4 collections non trouvées : le commentaire en fin de ligne « name: x.y  # github.com/... » était lu comme nom du paquet. Commentaires mis sur leur propre ligne ; les noms redeviennent artis3n.tailscale, ansible.windows, community.windows, community.general (source Galaxy).
- Preuve attendue : au prochain passage, le tableau n'a plus ni migration ni avertissement de recherche.

## 16/12 19:20 UTC : Renovate sort du mode silencieux, lot 8g vérifie aussi le nom .local
- Renovate : `"mode": "full"` dans renovate.json. L'app hébergée de Mend met les dépôts en mode silencieux par défaut (doc Renovate, hosted apps config) ; l'option du dépôt passe avant ce réglage du portail, sans clic chez Mend. Preuve attendue : le ticket « Renovate : tableau des mises à jour » apparaît au prochain passage.
- Lot 8g : la preuve compte aussi les entrées Bonjour restantes au catalogue (attendu 0), résout le nom .local du portable avant et après, et vérifie que le service Bonjour tourne encore.

## 16/12 19:15 UTC : lot 8g (Bonjour, réparation de la cause, prête, appliquée seulement quand Ocyan la lance)
- Cause prouvée par le lot 8f : mdnsNSP.dll est inscrite comme fournisseur de noms dans le catalogue Winsock (64 et 32 bits, actifs). Tout processus qui résout un nom la charge, dont des svchost protégés qui refusent le code non signé Microsoft : 741 refus (3033) en 7 jours, 536 le 16/12, depuis le redémarrage du 15/12. Notre rôle n'a pas touché la protection LSA (RunAsPPL déjà à 2).
- Réparation : désinscription officielle de la DLL (regsvr32 /u) après un point de restauration ; Bonjour et son service restent ; mDNS de Windows prend les noms .local (déjà actif).
- Preuve : tâche de mesure (refus depuis la réparation et l'heure d'avant), lancée 15 min après par amorcage/lot8g.sh.

## 16/12 19:00 UTC : lot 8d
- Pourquoi : après le lot 8c, Prefect ne redémarre plus mais la charge reste à 18. La charge compte les processus qui attendent ; le lot 8c en a vu jusqu'à 9 « gh » et plusieurs « node » à la fois.
- Mesure directe : 30 relevés sur 60 s des processus en attente, par unité, par commande, et qui lance « gh ».
- Hermes : cli-gh retiré (OK Ocyan 16/12 17:13) ; MCP lancés par npx chargés à la demande (`lazy`) ; passerelle de Hermes redémarrée pour lire la config du lot 8c.
- LiteLLM : recherche des dépendances corrigée (les copies de litellm dans vole/_venvs et les dépôts clonés ne comptent plus). Si banc flash VERT et aucune dépendance : copie datée puis suppression du dossier, du venv et de l'unité (oui d'Ocyan 16/12 16:25).

## 16/12 18:10 UTC : lot 8c (Prefect du VPS masqué, GLM toujours flash, LiteLLM, date énergie)
- Pourquoi : le lot 8b a montré que prefect-server.service était relancé 36 fois par heure sur le VPS alors que le serveur Prefect est sur la tour depuis le lot 7 ; c'était la vraie source de la charge. Ocyan 17:57 : « ATTENTION a bien utiliser glm flash et non le gros modele » (le banc du repli sur refus était rouge parce que le gros modèle expirait).
- prefect_serveur : sur le VPS, les anciennes unités Prefect sont copiées dans ~/sauvegardes/systemd puis masquées (systemd mask), à chaque passage.
- hermes_config : MEMORY.md de Hermes à 4 000 caractères au lieu de 2 200 (rien effacé) ; clé fixe et publique pour les fournisseurs qui passent par agentgateway (pas un secret) ; la config est réécrite dès qu'un réglage déclaré diffère.
- amorcage/lot8c.sh : mesure corrigée (une unité en boucle n'est plus comptée plusieurs fois), tout appel au gros modèle passe au flash, claude-empire lit agentgateway, LiteLLM supprimé si le banc flash est vert, date de reset de l'énergie au 17/12 avec report hebdomadaire, ligne de doctrine.
- Registre 318 à 323 (décisions d'Ocyan 17:53 et 17:57) ; 306 et 307 portent ses mots de 17:53.

## 16/12 17:50 UTC : lot 8b, délestage du VPS, Hermes rouvert, réglages posés une seule fois
- Pourquoi : Hermes ne s'ouvre plus (session.create coupé), charge 20 sur 2 cœurs, admis_total 0. Les minuteries qui tournent chaque minute ou toutes les 5 min et Hermes sont restés sur le VPS ; les lots 6 et 7 n'avaient déplacé que les gros services. rea passait par npx (30 s, tué) ; 3 tâches cron demandaient « sonnet », inconnu d'agentgateway (404).
- amorcage/lot8b.sh : mesure du processeur par unité avant et après (systemd-cgtop, top, total « Consumed » du journal) ; 13 minuteries arrêtées jusqu'au jeudi 17/12 07:00 avec retour automatique (empire-reprise-jeudi.timer, Persistent) ; tâches métier et GitOps dans ouvriers.slice (CPUQuota 50 %, Nice 10) ; tout est écrit dans capa.jsonl ; preuve en arrière-plan (charge sous 2 pendant 15 min, admis_total > 0) ajoutée à JOURNAL.md.
- hermes_config : rea installé une fois (~/.local/bin/rea), chargé à la demande (lazy), connect_timeout 180 ; rea n'est ajouté que si le programme est là ; skills.index_desc_limit 200 (registre 307).
- LiteLLM : banc lu sur la ligne VERT/ROUGE ; seules les dépendances vivantes comptent (pas les commentaires, copies de travail, journaux) ; suppression avec copie datée si rien de vivant.
- Réglages des appareils posés UNE fois (Ocyan 17:20) : Windows en stratégies (clés Policies), sshd automatique et relancé, plus de ListenAddress, pare-feu 22 pour le maillage ; Ubuntu : veille masquée, openssh-server actif sans ListenAddress, ufw 22 pour le maillage.
- Registre : 303, 306, 307 DÉCIDÉ (Ocyan 17:13) avec les chiffres ; 311 à 315 écartés (NeMo Switchyard, Portkey, langgraph-bigtool, MCP-Zero, skill-retrieval) ; 316 délestage, 317 mesure par unité.

## 16/12 16:40 UTC : lot 7 revu après la bascule vers agentgateway, rôle des portables Ubuntu, registre 302
- Pourquoi : Ocyan a relancé le lot 6 à 16:08 ; agentgateway a remplacé LiteLLM (14 sur 14 pareils). Le diagnostic du modèle muet ne sert plus.
- Lot 7, partie B : vérifie chaque modèle sur agentgateway, cherche le repli sur refus (content_policy_fallbacks de LiteLLM) dans agentgateway et lit ce que bascule_glm.py appelle. Rien ne redémarre LiteLLM (arrêté, désactivé, fichiers gardés comme filet).
- Lot 7, partie E : vérifie que Hermes voit les compétences ootto- (liens) ; sinon liens changés en copies.
- Lot 7, partie F : Betterleaks mesuré contre gitleaks ; remplace seulement s'il est plus rapide et attrape un faux jeton ; retour automatique.
- Portable : Headscale dit quand il a été vu la dernière fois.
- Nouveau rôle alimentation_portable et groupe portables_ubuntu (vide) : portables du père d'Ocyan, clients Nomad seulement.
- Registre : lignes 293 à 302 ; ligne 290 corrigée (le 3e serveur Nomad doit être toujours branché, pas un portable qui dort).

## 16/12 14:00 UTC : lot 7, serveur Prefect déménagé sur la tour (rôle prefect_serveur)
- Pourquoi : le VPS (2 cœurs) refuse tous les départs depuis le 15/12 (charge 9 à 16) et Prefect y est injoignable ; la tour (4 cœurs) est à 1,3. Ocyan a dit oui aux services lourds sur la tour le 16/12 à 01:25 UTC.
- Comment : amorcage/lot7.sh copie la base SQLite (l'original reste sur le VPS), lance le serveur sur la tour, relie 127.0.0.1:4200 du VPS à la tour par autossh -L, compare le nombre d'exécutions avant et après, et revient tout seul au serveur du VPS en cas d'écart.
- Ensuite le rôle prefect_serveur garde cet état ; il ne fait rien tant que le lot 7 n'a pas posé ses marqueurs. L'ancien tunnel -R sort de host_vars/vps.yml (Ansible ne l'arrête pas, le lot 7 le fait).
- Aussi dans le lot 7 : diagnostic de glm-5-3-uncensored sur agentgateway (240 s, sans bascule), nouvel essai du portable, mesure processeur du VPS par unité.

## 16/12 01:50 UTC : lot 6, outils officiels, portable dans l'inventaire, registre 292
- Pourquoi : décisions d'Ocyan de 01:25 (« OUI » lot 6, « OK je veux tout », « il faut régler ça », Ootto MIT seulement, rea-unlimited) et laptop prêt à 01:32 (droits corrigés).
- amorcage/lot6.sh : connecteur (délai cherché sous toutes ses formes, extrait du code affiché, temps réel d'un scan gitleaks, vraie lecture), bascule agentgateway refaite sans le motif « glm-* », portable (essai SSH puis Nomad), copie des dépôts MIT d'Ootto-AI, outils, mesures pour le lot 7.
- roles/outils_utilisateur : TruffleHog 3.100.1, Litestream 0.5.21, restic 0.20.0 depuis les versions officielles, somme SHA-256 vérifiée, dans ~/.local/bin sans sudo ; Scrapling 0.5.4 sur la tour seulement (attend python3-venv s'il manque). Testé en local : 2e passage changed=0.
- roles/portable_windows : Tailscale installé et joint seulement s'il manque (le portable est déjà 100.64.0.3) ; Nomad démarré tout de suite après l'installation.
- inventory/hosts.yml : portable décommenté (ocyan@100.64.0.3, clé empire_portable). La minuterie ne le touche jamais (--limit vps,tour).
- Registre : 262, 263 réécrits ; zéro perte 267 à 272 et lot 6 275 à 278 décidés par Ocyan ; 281 à 292 ajoutés (rea original, exterminateur d'appels, auto-amélioration, Nomad 3 serveurs, NUT, Kingfisher).

## 16/12 01:05 UTC : appel sans nom impossible, Nomad seul, zéro perte, indexation, registre 280
- Pourquoi : questions d'Ocyan de 00:52 (« appelait sans nom », Nomad autonome, « je veux rien perdre », Ootto, rea, réflexe de compétence) et de 01:00 et 01:03 (tout indexer, Scrapling).
- Appel sans nom : clé par programme sur agentgateway testée en local (sans clé 401, programme non autorisé 403, bonne clé 200, nom écrit par la passerelle). docs/audit/agentgateway_cles_par_programme.md.
- Nomad : le play « Jobs Nomad » prend tout fichier de nomad/jobs et n'a plus le tag root : ansible-pull le soumet seul (plan puis run seulement si changé). Workers Prefect déplacés dans nomad/brouillons (le worker systemd de la tour tourne déjà).
- Portable : amorcage/portable_cle.sh trouve la clé que le VPS utilise pour la tour (le lot 5 cherchait id_ed25519.pub, absent) et affiche la ligne PowerShell. Inventaire : ansible_ssh_private_key_file ~/.ssh/empire_portable.
- Registre : 258 à 261 décidés par Ocyan à 00:52 ; 262 et 263 précisés ; 264 à 280 ajoutés (proposés).

## 2026-12-15 : déclaration des changements faits à la main aujourd'hui

- **Hermes passe sur GLM** (`~/.hermes/config.yaml`, provider ghost, modèle glm-5-3-flash-uncensored).
  Pourquoi : quota Claude épuisé jusqu'au jeudi 17 déc. Copie de l'ancien fichier : `config.yaml.avant-glm-20261215`.
  Retour jeudi : `modele_actif: claude`.
- **Tunnel `prefect-tunnel-tour`** (VPS, autossh `-R 4200`).
  Pourquoi : le VPS est bridé à 30 % de CPU par Hostinger ; la tour (4 cœurs) doit prendre le calcul via Prefect.
- **Worker `prefect-worker-tour`** (tour, uv + Prefect 3.9.8, pool `tour`, linger).
  Pourquoi : même raison, répartir la charge.
- **Création de ce dépôt.**
  Pourquoi : arrêter la dérive due aux changements faits à la main par SSH.

## 2026-12-15 : répartition sur tous les appareils (déclarée, pas appliquée)

- **Nomad** (serveur sur la tour, clients tour, VPS, portable) et **Headscale + Tailscale** (maillage privé).
  Pourquoi : Ocyan veut que le système s'étende tout seul sur chaque appareil connecté, au lieu de dépendre d'une seule machine.
- **Portable** : pool Nomad `portable`, priorité basse, calcule seulement sur le secteur.
  Pourquoi : Ocyan demande d'inclure le portable ; la batterie ne doit pas être vidée.
- **iPhone** : membres du maillage seulement. Pourquoi : iOS ne fait pas tourner d'agent Nomad.

## 15/12 : nettoyage de la ligne de base
La ligne de base de ~/empire-ia a pris 28707 fichiers au lieu d'environ 523, car Git a suivi des dossiers de copies de sauvegarde et de cache entiers.
Le bloc amorcage/bloc_nettoyage.txt les sort de Git (git rm --cached, les fichiers restent sur le disque), complète .gitignore et relance un --check.

## 15/12 : état d'exécution hors Git, modes des unités
- Nettoyage 1 (5b5d7093) : 189 fichiers de sauvegarde sortis ; il restait 83 712 fichiers suivis, dont 28 150 dans travail/.
- Bloc amorcage/bloc_etat_hors_git.txt : sépare la configuration (Git) de l'état d'exécution (hors Git) : travail/, claude-jobs/, etat/ sauf chemin_critique.md et registre_modules.md, JOURNAL.md, VERMINES.md, config/energie_etat.json, *.lock.
- Les unités systemd sont en 0664 sur les machines (umask de godadmin) : le dépôt dit maintenant 0664, donc le --check ne signale plus de faux écart.

## 15/12 : audit « modules officiels seulement »
- Rôle maison tailscale_client et amorcage/nouvel_appareil.sh remplacés par le rôle officiel artis3n.tailscale.machine (collection artis3n.tailscale 1.2.1).
- amorcage/portable_windows.ps1 remplacé par le rôle portable_windows, fait seulement de modules officiels ansible.windows et community.windows.
- Secteur seulement sur un portable Linux : déplacé dans le rôle nomad (fonctions natives systemd et udev).
- requirements.yml fige les versions des collections ; la minuterie les installe avant chaque passage.
- Bloc amorcage/bloc_passe3.txt : état d'exécution hors Git par type de fichier, état du planificateur de Hermes hors Git, installation des collections, --check.

## 15/12 21:30 UTC : étape 4 (jobs.json, inventaire, audit)
- Pourquoi : après la passe 3, la seule dérive restante était ~/.hermes/cron/jobs.json, que Hermes réécrit à chaque tâche (last_run_at, compteurs).
- Quoi : filtre clean de Git (gitattributes) avec jq 1.8.1 officiel ; Git compare la définition des tâches sans leur état. Ajouté au rôle hermes_config pour que ça tienne.
- Ajouté : amorcage/inventaire_modules.sh (lecture seule), docs/AUDIT_MODULES.md.
- Trouvé : ansible-core 2.16.3 sur le VPS, artis3n.tailscale exige 2.18.

## 15/12 21:30 UTC : le dépôt s'aligne sur le maillage réel
- Pourquoi : Headscale 0.29.8 tourne déjà (contrôle 10.77.0.1:8080, VPS 100.64.0.1, tour 100.64.0.2, portable 100.64.0.3), NATS 2.15.3 aussi. Le dépôt décrivait un serveur à créer.
- Quoi : plays Headscale et Tailscale désactivés (commentés) jusqu'au réalignement ; maillage_url, adresse du serveur Nomad et du portable mis aux adresses réelles ; étape 4 lit la config Headscale, tailscale status et NATS.

## 2026-12-15 21:40 : étape 5, modules retirés (décisions d'Ocyan 21:21 et 21:24)

- **Mem0 retiré, souvenirs transférés dans Honcho** (`amorcage/etape5.sh`).
  Export avec le SDK officiel mem0ai sur une copie (sauvegarde `~/sauvegardes/mem0-*`), import avec le SDK
  officiel honcho-ai 2.11.0 dans l'espace empire-ia, pair Ocyan, session `import-mem0-20261215`, dates et
  source gardées. Mem0 n'est arrêté que si le nombre et tous les textes concordent. Données gardées sur disque.
- **Plus de LLM sur le processeur de la tour.** Ollama arrêté et désactivé sur la tour (modèles gardés),
  tunnel `tour-ollama.service` désactivé sur le VPS. Les appels restants vers 11434 sont listés pour GLM.
- **Rôle `modules_retires`** : garde ces unités arrêtées quand le mode appliquer sera actif
  (listes par machine dans `inventory/hosts.yml`). Sondes Gatus l02 et l24 retirées.

## 2026-12-15 22:00 : étape 6

- **Étape 5 prouvée** : 40 souvenirs Mem0 = 40 dans Honcho (session import-mem0-20261215), 40/40 textes retrouvés,
  3 trouvés par recherche ; Mem0 arrêté, sauvegarde `~/sauvegardes/mem0-20261215-1645`.
- **Ollama de la tour** : un `ollama serve` tournait hors systemd (unités déjà désactivées). L'étape 6 trouve ce qui
  le lance, l'arrête et masque ollama.service. Tunnel VPS 11435 vers cet Ollama désactivé.
- **LiteLLM** : plus aucune cible Ollama. libre-qwen, gratuit et gratuit-qwen gardent leur nom et pointent vers GLM
  (règle d'Ocyan 15/12 08:37) ; replis vers qwen retirés (aucun repli). Retour automatique à l'ancienne config si
  LiteLLM ne redémarre pas.
- **ansible-core 2.21.7** par pip dans `~/.local/share/ansible-core` (Ubuntu donne 2.16.3) ; l'unité ansible-pull
  utilise `~/.local/bin`. **community.general 12.6.8** figée ; le filtre Git de Hermes passe par le module officiel
  `community.general.git_config` au lieu d'une commande.

## 15/12 22:15 UTC : registre de tous les modules, réparation de LiteLLM
- Pourquoi : Ocyan veut que chaque module jamais discuté soit écrit pour toujours et compté jusqu'à 0 « pas en service ». LiteLLM (5798) refuse les connexions depuis le redémarrage de l'étape 6.
- docs/REGISTRE_MODULES.md : 118 modules (97 de l'audit + 21 décisions de 21:21 à 22:10), 57 pas encore en service.
- amorcage/etape7a.sh : diagnostic de litellm-glm, relance avec la config d'avant l'étape 6, pose du registre dans ~/empire-ia/etat/.
- Plan ajouté après Nomad : osquery + Trivy (découverte), Backstage (catalogue), découverte native de Nomad (registre vivant ; Consul et Syft rejetés à 22:15), rapprochement catalogue / inventaire réel.

## 15/12 22:35 UTC : étape 7b, LiteLLM sans Ollama avec preuve par appel
- Pourquoi : l'étape 7a a remis LiteLLM en vie (196 s) mais avec l'ancienne config, qui appelle encore Ollama sur 11435 (erreurs « gratuit » et « gratuit-qwen »). À l'étape 6, la nouvelle config avait seulement été jugée trop tôt (90 s).
- amorcage/etape7b.sh : nouvelle config, attente 300 s, un vrai appel par nom (glm, gratuit, libre-qwen, gratuit-qwen), résultat dans etat/diag_etape7b.txt.
- Registre : 163 modules (outils de choix : CNCF Landscape, OSS Insight, OpenSSF Scorecard, Tech Radar, Build Your Own Radar, dates de revue des ADR).

## 15/12 22:50 UTC : étape 7c + chasse au fait maison au registre
- Pourquoi : à l'étape 7b, LiteLLM était vivant avec la nouvelle config, mais la porte a refusé les 4 appels de preuve (403) : l'appel arrivait sans en-tête X-Porte-Appelant, donc « inconnu ». Ocyan demande aussi quel module chasse le fait maison.
- amorcage/etape7c.sh : compte qui passe à la porte depuis 17:00 HE (appelant, code) ; montre comment LiteLLM et Hermes se nomment ; gratuit-gemini vers GLM (Gemini rejeté) ; retire les 2 dernières mentions d'Ollama si ce sont des commentaires, sinon arrêt ; relance avec attente de 300 s et retour arrière ; un vrai appel par nom avec l'en-tête x-pass-x-porte-appelant: sonde (LiteLLM le transmet sans le préfixe) ; écrit etat/diag_etape7c.txt.
- amorcage/litellm_nettoyage_7c.py : la modification de config, avec contrôles (aucune cible gemini, noms de modèles inchangés).
- Registre 174 : Conftest, règles Semgrep « fait maison », Renovate replacement rules, LibCST, LiteLLM virtual keys (PROPOSÉ) ; OpenRewrite (REJETÉ pour Python) ; Bifrost, Portkey gateway, Envoy AI Gateway, TensorZero, Kong AI Gateway (À L'ÉTUDE). Gemini passe en RETRAIT EN COURS.

## 15/12 22:58 UTC : l'inventaire du VPS alimente le registre (222 modules)
- Pourquoi : des modules installés sur le VPS (~/empire-ia/vole) n'étaient pas au registre. Le registre ne doit plus dépendre de ce que quelqu'un pense à y écrire.
- docs/inventaire/vps.txt : inventaire brut (vole, venvs) ; outils/generer_registre.py ajoute seul une ligne pour tout élément absent du registre : « MAISON À REMPLACER » pour un fichier maison, « NON INSCRIT » pour le reste. Les deux comptent comme pas en service.
- Étape 7c, partie d) : écrit etat/inventaire_brut.txt (vole, venvs et leurs paquets, unités systemd, conteneurs Docker, tâches Nomad, plugins et skills de Hermes, /opt) ; donne aussi les noms de modèles LiteLLM et l'adresse amont de Ghost, nécessaires à la proposition agentgateway.
- Registre : agentgateway (PROPOSÉ), new-api, claude-code-router, Higress, Agent Router (ex Envoy AI Gateway, dépôt confirmé) à l'étude ; 16 modules trouvés dans vole et les venvs (MoneyPrinterTurbo, Voyager, Postiz, shopify-mcp, DSers MCP, Instaloader, instagram-account-mcp, librosa, auto-subtitle, ProactiveAgent, analytix, GPT Researcher, browser-use, Guardrails AI, MediaPipe, Hermes self-evolution) ; 28 fichiers maison.
- Plus tard, l'inventaire passe à osquery (déjà décidé) : il remplace la partie d) maison.

## 15/12 23:00 UTC : colonne « Options éteintes sans raison » au registre (225 modules)
- Pourquoi : Ocyan veut qu'aucune option d'un module ne soit éteinte en silence, pour que chaque module serve à 100 %.
- Règle écrite au registre : chaque option est allumée, ou éteinte avec une raison écrite. Méthode en mode vérifier : CUE (schéma complet contre notre config), Conftest (refuse une option éteinte sans raison), OpenFeature + flagd (interrupteurs de notre propre code), Gatus (une sonde par fonction importante). Ordre : LiteLLM ou agentgateway, Hermes, Honcho, Prefect, Gatus.
- Valeurs connues : LiteLLM fallbacks éteints avec raison (règle d'Ocyan) ; Hermes qqbot et weixin allumés sans usage, empire-parler éteint sans raison écrite. Le reste : à mesurer.
- Ajouts : CUE, OpenFeature, flagd (PROPOSÉ).

## 15/12 23:15 UTC : étape 7d, rendre GLM à Hermes
- Pourquoi (diag 7c) : depuis 17:00 HE, la porte a refusé 52 appels « inconnu » (403). Hermes appelle GLM par LiteLLM sans nom d'appelant ; la porte n'admet un appel sans nom que si le drapeau de bascule est actif et a moins de 600 s. LiteLLM ne transmet pas non plus l'en-tête X-Porte-Appelant (le fournisseur ghost-tos de Hermes envoie tos_production, perdu en route).
- amorcage/etape7d.sh : état du drapeau et de son programme ; relance d'une unité utilisateur de bascule arrêtée (pas de sudo) ; LiteLLM transmet l'en-tête par le réglage officiel forward_client_headers_to_llm_api (noms qui vont à la porte seulement) ; preuves sans nom et avec tos_production ; ce que la porte a vu ; derniers refus vus par Hermes. Sortie : etat/diag_etape7d.txt.
- Pas fait : ajouter un appelant « litellm » à la liste de la porte (fichier root, sudo, change la règle de la porte : attend le oui d'Ocyan).
- Noté : LiteLLM a dangerously_permit_weak_or_unset_master_key: true ; il reste lié à 127.0.0.1. Hermes garde fallback_providers vers ghost (même cible).

## 15/12 23:20 UTC : lot 1, chantiers en parallèle dans une seule commande
- Pourquoi : Ocyan veut une seule commande qui lance plusieurs chantiers en parallèle sans étape à suivre.
- amorcage/lot1.sh lance en même temps 6 chantiers, chacun avec son fichier etat/lot1_<nom>.txt, et un résumé etat/resume_lot1.txt :
  1. hermes_nom : attend la fin de la 7d ; si LiteLLM transmet bien le nom (tos_production = 200), le fournisseur ghost de Hermes se nomme bascule_quota (réglage officiel providers.ghost.extra_headers, cas d de la porte) ; relance Hermes seulement s'il ne relit pas sa config en 2 min.
  2. inventaire : découpe inventaire_brut.txt en petits fichiers par type (le gros ne passe pas par le connecteur).
  3. options_litellm : schéma officiel de LiteLLM (ConfigGeneralSettings, Router) contre notre config ; liste les options éteintes par défaut.
  4. options_hermes : plugins sur disque ni allumés ni éteints, options à false/off/0 dans la config de Hermes.
  5. appelants : chaque fichier qui appelle 5798/5799 et s'il se nomme à la porte ; porte sur 24 h.
  6. prefect_etat : réserves de travail et exécutions en retard (lecture seule).
- Hors lot (sudo ou oui d'Ocyan) : appelant « litellm » à la porte, mode appliquer, honcho-ollama, plugins qqbot et weixin.

## 15/12 23:25 UTC : mode appliquer, faits des 105 changements, Nomad Autoscaler
- Pourquoi : oui d'Ocyan à 23:12 « oui, mode appliquer sur le VPS et la tour ».
- roles/ansible_pull : gitops_mode passe à appliquer. Les plays sudo (tag root) restent hors minuterie.
- amorcage/lot1.sh, chantier 9 « gitops » : contrôle à blanc, puis application si le contrôle passe, puis preuve que l'unité n'a plus --check.
- amorcage/lot1.sh, chantiers 7 et 8 (lecture seule) : état réel de chacun des 105 changements de l'audit (inventory/verdicts.json) et des priorités (Mem0 qui tourne encore, repli Gemini de rythme_kanban, OSS Insight, ADR, fichiers de version d'agentgateway).
- inventory/verdicts.yml et .json : les 105 changements décidés par l'audit (49 remplacer, 56 retirer), état « à préparer ». Les 56 retraits attendent le oui séparé d'Ocyan.
- Registre 228 : Nomad Autoscaler (hashicorp/nomad-autoscaler ★479, v0.6.0), dépend de Nomad ; ligne 16 (minuterie en mode appliquer) passe EN COURS.

## 15/12 23:35 UTC : qui a décidé quoi
- Pourquoi : Ocyan, 23:17 : « je n'ai jamais personnellement dit oui ou non à 82 modules… on a décidé pour moi ».
- Registre : colonne « Décidé par ». « Ocyan » seulement quand un message de lui le dit (heure + ses mots). Les 56 retirer, 49 remplacer et rejets de l'audit = « proposé par Claude, en attente d'Ocyan ». Les REJETÉ sans mot de lui passent PROPOSÉ. 27 lignes DÉCIDÉ ou RETIRÉ ont « non noté » : auteur à retrouver dans la conversation.
- Numérotation : MADR, Backstage Tech Insights et Nomad Autoscaler passent en fin de registre (226 à 228), pour que les numéros 1 à 225 restent ceux de l'audit.
- docs/A_TRANCHER.md : les 72 propositions qui attendent son oui, une ligne chacune avec la raison en mots simples.
- inventory/verdicts.yml et .json : champ decide_par ; rien n'est retiré ni remplacé sans son oui.
- Étape 7d finie (23:16:41 UTC) : LiteLLM transmet le nom d'appelant ; tos_production 200, sans nom 403.

## 15/12 23:45 UTC : oui d'Ocyan de 23:31
- Pourquoi : Ocyan 23:31 : « pour les choses que je n'ai pas répondu précisément considère que j'approuve ».
- Approuvés (arrêter et désactiver, données gardées ; en mode vérifier puis appliqués) : rejets 80, 81, 83, 84, 85, 86, 87, 88, 91, 111, 113, 122, 123, 161, 192 ; retraits 18, 21, 30, 133, 145, 195, 214, 217, 222, 224, 225, 127, 128, 129, 92, 75.
- En attente (il a posé une question) : 25, 27, 121, 149, 31, 46, 60, 62, 63, 65, 68, 210, 212, 73, 220, 77, 137, 143, 198, 144, 208, 215, 93, 107 et les 15 jamais installés. Réponses : audit-modules/reponses_ocyan.md.
- 103 (cache Redis) : garder tant que LiteLLM reste. 218 (repli_refus.py) : garder tel quel, en attente.

## 15/12 23:50 UTC : preuves pour les questions d'Ocyan (23:31)
- Pourquoi : il a demandé d'où venaient « projet arrêté », « quota Codex », « aucun signe de travail », « Hermes le fait déjà ».
- amorcage/lot2.sh : 7 chantiers en lecture seule (RouteLLM, cron Perfection des skills, signes de travail, fonctions Hermes, modules équivalents, les 15 jamais installés) ; relance le connecteur de lecture s'il est une unité utilisateur.
- audit-modules/reponses_ocyan.md : réponses en mots simples, avec ce qui est prouvé et ce qui reste à prouver.
- Ligne 77 : raison « quota Codex » retirée. Lignes 171 claude-code-router et 179 instagram-account-mcp : plus proposées au retrait.

## 16/12 00:05 UTC : décisions d'Ocyan de 23:50 et un MCP pour chaque service
- Pourquoi : Ocyan 23:50 : « je dis OK » (171, 179) ; « TOUT services numérique que j'utilise je les veux en mpc d'une manière ou d'une autre ».
- Décidé par Ocyan 23:50 : 171 claude-code-router et 179 instagram-account-mcp, à mettre en service (mode vérifier d'abord). Rejets 93 (jeton Claude sur GitHub) et 107 (compilateurs de traces) gardés, « tant que l'équivalent officiel fait le même travail ».
- 103 cache Redis : part le jour où agentgateway remplace LiteLLM (agentgateway n'a pas de cache de réponses) ; « même appel deux fois » va au cache_policy de Prefect et aux skills Hermes.
- Registre 229 à 252 : un MCP par service (Instagram décidé ; les autres proposés par Claude, en attente d'Ocyan) + générateurs fastmcp et CLI-Anything. Détail : docs/audit/mcp_services.md.

## 16/12 00:20 UTC : rôle claude_code_router (171) et lot 3
- Pourquoi : Ocyan 23:50 « je dis OK » pour claude-code-router.
- roles/claude_code_router : installe le paquet npm et pointe Claude Code vers GLM par LiteLLM (nom d'appelant claude_code_router, aucun repli). Éteint (ccr_actif: false) jusqu'à ce que le mode vérifier passe et que la porte accepte ce nom.
- 179 instagram-account-mcp : rien à installer avant l'app Meta d'Ocyan (son étape).
- amorcage/lot3.sh : cause de la panne de lecture du connecteur, lecture seule.

## 16/12 00:30 UTC : « on fait tout ce soir » (Ocyan 00:04)
- agentgateway remplace LiteLLM ce soir (169) : amorcage/lot4.sh traduit la config LiteLLM avec l'outil officiel (agentgateway import --from litellm), essaie chaque nom sur 15798, bascule sur 5798 seulement si tout passe, revient seul à LiteLLM sinon. LiteLLM gardé sur disque ; retour : amorcage/retour_litellm.sh. Redis (103) s'arrête avec la bascule.
- osquery (112) : rôle osquery, dépôt apt officiel, tag root. Nomad Autoscaler (228) : nomad/jobs/autoscaler.nomad.hcl, binaire 0.6.0 à somme vérifiée, soumis par le play « Jobs Nomad ».
- promptfoo (60) et Phoenix (62) arrêtés par le lot 4, données gardées. Langfuse reste.
- OpenHands (65) : Claude propose ruff, ansible-lint, shellcheck/shfmt (0 appel) puis Aider en un seul coup (256), mini-swe-agent en secours (257).

## 16/12 00:45 UTC : lot 5, Nomad tout allumé, portable Windows, équipes d'agents expertes
- Pourquoi : lot 4 (00:25) a montré la cause de la panne du connecteur (scan gitleaks hors délai, échec fermé) et un essai agentgateway sans nom d'appelant (403 partout). Ocyan 00:23 : Nomad avec toutes ses fonctions, la charge partagée avec le portable et la tour.
- amorcage/lot5.sh : délai du scan gitleaks porté à 60 s (scan gardé, copie .avant-lot5) ; essai agentgateway refait avec X-Porte-Appelant, bascule seulement si mêmes réponses que LiteLLM (refus compris) ; arrêt de CrewAI (63) et smolagents (68), fichiers gardés ; lecture d'Ootto et REA ; état de Nomad et des gros consommateurs du VPS ; commande PowerShell du portable.
- roles/nomad : placement par charge, préemption, mémoire empruntée, vidage avant arrêt, mesures Prometheus pour l'Autoscaler. Validé avec Nomad 2.1.1. Liste allumé/éteint : docs/audit/nomad_options.md.
- roles/portable_windows : relance au rebranchement (événement 105 de Kernel-Power), vidage avant arrêt, mesures ; version 2.1.1.
- Faits Ansible lus par ansible_facts (inject_facts_as_vars = False) : prêt pour ansible-core 2.24.
- Registre 263 : 251 fastmcp décidé (Ocyan 00:18) ; 229 et 232 apps Meta et TikTok acceptées (00:18) ; 258 à 263 (Agent Skills, juge Langfuse, jeux de tests Langfuse, DSPy + GEPA, Ootto, rea-unlimited). Rapport : docs/audit/equipes_agents_expertes.md.
- 16/12 17:10 UTC : lot 8. repli_refus.py passe sur agentgateway (le repli de LiteLLM était vide, lot 7) ; LiteLLM supprimé avec copie datée seulement si plus rien n'en dépend et si le banc est VERT (Ocyan 16:25). rea original (npm rea-agents 7.1.0, MIT) déclaré comme serveur MCP de Hermes par le rôle hermes_config, si Node.js est à la bonne version (Ocyan 16:51) ; rea-unlimited seulement archivé dans les refus. Réglages d'appareil en état désiré (Ocyan 16:47) : portable_windows/tasks/reglages.yml (veille et hibernation jamais sur le secteur, couvercle = rien, Wi-Fi et USB sans économie, cartes réseau jamais éteintes, démarrage rapide coupé) et alimentation_portable (Wi-Fi NetworkManager, udev, GNOME) ; le play des portables Ubuntu passe en become. Registre 310 (routage : vLLM Semantic Router proposé pour les modèles, choix natif de Hermes gardé pour les compétences).

- 16/12 18:45 UTC : `cp -n` remplacé par un test « existe déjà ? » dans lot8c.sh (avertissement de cp sur le VPS ; `--update=none` n existe pas sur les coreutils plus anciens de la tour). Règle : plus de `cp -n` dans le dépôt.

## 16/12 18:55 UTC : lot 8e
- Règle d Ocyan 18:45 : réparer la cause, jamais supprimer pour faire taire une erreur ; méthode obra/superpowers systematic-debugging (registre 324, règle 325).
- Portable : rôle portable_windows/bonjour.yml (tag bonjour). Diagnostic en lecture seule de la fenêtre « mdnsNSP.dll bloqué » ; réparation (désinscrire seulement le fournisseur de noms de Bonjour par regsvr32 /u, Bonjour et la protection LSA gardés) sur oui d Ocyan avec -e portable_bonjour_reparer=true.

## 16/12 19:00 UTC : lot 8f
- Bonjour : le lot 8e disait « fournisseur non inscrit » malgré 735 blocages ; la vérification par netsh à distance n est pas fiable. Diagnostic refait par le registre (NameSpace_Catalog5 64 et 32 bits), paquets LSA, détail et nombre des blocages par jour. Lecture seule. La réparation vérifie aussi par le registre.

## 16/12 19:10 UTC : Renovate
- Après l installation de l app Mend par Ocyan : aucune PR, aucun ticket, aucune branche Renovate sur le dépôt. Config posée directement (renovate.json) : mineures groupées une fois par semaine (lundi avant 6 h, heure de Toronto), majeures sur clic dans le tableau, alertes de sécurité tout de suite, 3 jours d attente après une sortie, jamais de fusion automatique (les lots appliquent). Versions figées des rôles annotées « # renovate: » (headscale, jq, rea, scrapling, prefect, nomad) ; requirements.yml lu par le gestionnaire ansible-galaxy. Validé par renovate-config-validator.

## 17/12 01:55 UTC : lot 10c, compteur du juge et Reels à juger
- Cause du compteur du juge à 0 : les NON d'Ocyan dits en conversation sont écrits par Hermes (« par: hermes ») dans
  approbations.jsonl, lignes écartées exprès. Ta parole reste dans verdict_ocyan.json (source « parole d'Ocyan »).
  Rôle production_juge : juge_fiabilite.py lit aussi ces lignes-là, et seulement elles ; essai synthétique dans Molecule.
- amorcage/lot10c.sh : les 10 Reels envoyés et pas jugés, réencodés sous 4 Mo (FFmpeg, 1080x1920, son gardé) depuis
  la copie reçue ou la plus proche d'avant l'envoi ; cause live de chaque rouge de production ; nom de l'appelant sans nom
  qui a vidé GLM ; cause des alertes Falco (exceptions au lot root).

## 17/12 lot « zéro maison »
Ocyan 14:01 UTC « je veux plus aucune pièce maison ». docs/PIECES_MAISON.md : chaque famille de pièce maison et le module
officiel qui la remplace. amorcage/zero_maison.sh : osquery (sudo, sur son oui), inventaire VPS + tour
(etat/pieces_maison.md), arrêt sur son oui, archive dans l'historique git de ~/empire-ia puis suppression sur son oui,
sonde Gatus zero-maison (rouge tant qu'il reste une pièce), lignes TROU pour chaque fonction sans remplaçant en service.

## 17/12 définition de « en service »
Ocyan 14:13-14:15 UTC. docs/REGLES_PRODUCTION.md (définition mot pour mot + ses règles) écrit dans ~/.hermes/SOUL.md par
le rôle hermes_config, sonde hermes-regles poussée par Ansible (pas par Hermes). docs/SLO_MODULES.json : les champs SLO
de chaque module du registre (8 remplis, le reste « à définir »). compte_modules.py : une sonde verte s'appelle RÉPOND, et
etat/vrai_compte.txt donne le niveau de chaque module (1 à 5, DÉGRADÉ). eau_mesure.py et controle_visages.py appellent
gatus_pointer.sh par sh (les sondes eau restaient rouges alors que eau.txt s'écrivait).

## 17/12 : reprise autonome (Ocyan 14:25 UTC « gitops et ansible-pull en full autonome »)
- amorcage/reprise.sh : le dernier bloc à coller. Top CPU VPS + tour, passage complet du dépôt (remet les unités du
  dépôt arrêtées par le lot zéro maison : empire-eau, models-dev, empire-preuves, empire-garde-ghost), ansible-pull
  automatique toutes les 30 min, un seul sudo pour la minuterie root (VPS + tour), vrai compte par niveaux + ntfy.
- pieces_maison.py : une unité posée par le dépôt (programme livré par roles/*/files ou nom déclaré dans un rôle)
  n'est plus jamais classée maison.

## 17/12, anti-glissement couches 1 et 2 (Ocyan 17:15 « ce que je veux c'est que ça glisse pas justement », « Oui, tout »)
- Couche 1, bloquer avant la mise en place : Conftest refuse toute tâche apt qui relirait les index à chaque passage
  (cause mesurée du passage de 28 min) ; Molecule mesure le passage « rien à changer » et refuse le commit au-delà de
  5 min ; promtool teste les règles d'alerte avant toute machine. La durée mesurée est notée sur le commit (passage_ci).
- Couche 2, voir venir : delais.py publie chaque application de commit dans node_exporter (collecteur textfile officiel) ;
  alertes de tendance (predict_linear) pour le
  délai commit -> VPS, le CPU du VPS (25 %) et l'avancée par heure ; alertes de combustion du budget sur deux fenêtres
  pour tous les SLO de Sloth. Tout part sur ntfy par Alertmanager.
- Preuve : etat/garde_derive.txt (objectif, niveau de la charte, dernière alerte), réécrite à chaque passage.
- SLO gitops (Sloth) pas encore posé : la charte exige un canari pour un SLO événementiel, à construire d'abord.
- HolmesGPT : pas posé. Il ne peut pas utiliser l'abonnement Claude (conditions d'Anthropic), choix en attente d'Ocyan.

## 17/12, intégration : « valide » débloquée et main de nouveau verte

- « valide » refusait d'avancer sur 7cff2ee : GitHub refuse au jeton du CI tout commit qui change `.github/workflows`
  (permission « workflows », qu'aucun jeton d'Actions ne peut recevoir). 7cff2ee (lint et Molecule verts) promu à la main.
- Les vérifications de la barrière 1 vivent maintenant dans `ci/verifs.sh` : en ajouter une ne touche plus le workflow,
  donc « valide » avance seule. Le job 3 dit clairement quand un commit change le workflow et demande la promotion.
- 8a61b58 (budget bascule_quota) cassait Molecule : machine neuve sans agentgateway (posé au lot 4). L'inclusion est
  marquée `molecule-notest` ; le même budget reste prouvé sur le vrai binaire par `ci/verifs.sh budget_bascule`.
- Fusion de la session Eau (cache des faits 30 min, sous-ensemble min, version de Prefect par uv, cause du CPU par
  service). Intégration : son essai `eau_cause.py --tester` va dans `ci/verifs.sh` (workflow inchangé) ; les plays
  Nomad et portables Ubuntu relèvent aussi les faits réseau, car alimentation_portable lit l'adresse de tailscale0.
- Fusion de la session Modules (832b824) : osquery mesure INSTALLÉ et DÉMARRÉ, taux d'erreur par ligne du compte,
  fiches, SLO et sondes pour node_exporter et ntfy, canari ntfy depuis la tour, sonde de livraison Alertmanager.
- Fusion de la session Squelette (lot-squelette-1 ed8ecb6, lot-squelette-2 3b92d93). Intégration : ligne trop longue
  corrigée dans hermes_config, essais `squelette.py` et `appels_repetes.py` ajoutés à `ci/verifs.sh`.
