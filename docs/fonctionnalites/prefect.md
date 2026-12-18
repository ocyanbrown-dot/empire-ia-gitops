# Carte des fonctionnalités : Prefect

Règle [R-17] (Ocyan 18/12 21:37Z) : « Il suffit d'être assez proche des modules qu'on a déjà, puis de savoir exactement
toutes les fonctionnalités que les modules qu'on a déjà font vraiment. » Avant de chercher un nouveau module ou de
déclarer un trou, on cherche ici si un module qu'on a déjà fait le travail.

- Module : Prefect (serveur, workers, SDK, CLI, intégrations prefect-*), dépôt PrefectHQ/prefect, lignes du registre 19
  (serveur), 20 (worker), 106, 284 et 329 (cache), 248 (MCP), 264 et 348 (Automations), 271 (transactions), 328 (pull),
  362 (exporteur PrefectHQ/prometheus-prefect-exporter 5.3.0)
- Version figée : 3.9.8 (roles/prefect_worker/defaults/main.yml, `prefect_version`) ; exporteur 5.3.0 figé par empreinte
  (roles/prefect_serveur/defaults/main.yml)
- Sources lues : documentation officielle v3 (www.prefect.io/docs, branche « latest » de la v3, pas une page figée à
  3.9.8) : index llms.txt, concepts/automations, concepts/event-triggers, concepts/webhooks, concepts/slas,
  concepts/caching, concepts/global-concurrency-limits, concepts/assets, how-to-guides/deployments/prefect-yaml,
  how-to-guides/automations/creating-deployment-triggers et chaining-deployments-with-events, api-ref/cli/automation,
  api-ref/cli/worker, api-ref/cli/shell, advanced/self-hosted, advanced/security-settings, advanced/interactive,
  advanced/detect-zombie-flows, advanced/infrastructure-as-code. Ce qui n'a pas été relu page par page est marqué
  « à vérifier ».
- Lu le : 18/12/2026, par : sous-agent « cartes des fonctionnalités » (session Claude Duet)

État réel lu dans le dépôt : serveur sur la tour (prefect-server.service, SQLite, 127.0.0.1:4200, relayé sur le
maillage par maillage_serve), un pool « eau » de type process, worker tour-1 (files tour et commun, --limit 4,
PREFECT_RESULTS_PERSIST_BY_DEFAULT=true), canari et témoin déployés par canari_prefect.py, flux « etape » déployé par
deployer_flux.py, 2 automatisations et 2 blocs posés par automations_prefect.py, exporteur Prometheus officiel actif.

## Fonctionnalités

| fonctionnalité | ce qu'elle fait | réglage (fichier ou clé) | état | raison si OFF ou SANS OBJET | travail maison qu'elle peut remplacer |
|---|---|---|---|---|---|
| Serveur API + interface | API REST, interface web, historique des exécutions | prefect-server.service, `prefect server start` | ON | | |
| Adresse de l'API vue par l'interface | l'interface ouverte depuis le maillage appelle la bonne adresse | PREFECT_SERVER_UI_API_URL | ON | | |
| Base SQLite | stockage du serveur unique | ~/.prefect/prefect.db (défaut) | ON | | |
| Base PostgreSQL | plusieurs serveurs sur une même base | PREFECT_SERVER_DATABASE_CONNECTION_URL | SANS OBJET | un seul serveur (tour) ; SQLite suffit selon la doc tant qu'il est seul | |
| Migrations séparées | migrations hors démarrage | PREFECT_SERVER_DATABASE_MIGRATE_ON_START, `prefect server database upgrade` | à vérifier | | |
| Messagerie Redis (prefect-redis) | événements, cache et baux partagés entre plusieurs serveurs | PREFECT_SERVER_EVENTS_MESSAGING_BROKER, PREFECT_SERVER_CONCURRENCY_LEASE_STORAGE | SANS OBJET | un seul serveur | |
| Docket sur Redis | services de fond dans plusieurs processus sans doublon | PREFECT_SERVER_DOCKET_URL | SANS OBJET | un seul processus de services | |
| Services de fond séparés | `prefect server services start`, API avec --no-services | prefect-server.service | SANS OBJET | serveur unique : services dans le même processus | |
| Planificateur (scheduler) | crée les exécutions des horaires | PREFECT_SERVER_SERVICES_SCHEDULER_ENABLED (défaut) | ON | | horaire de chaine_reel_lancer.sh (Hermes cron) |
| Détection des retards (late runs) | passe en Late une exécution non prise | service late runs (défaut) | ON | | |
| Foreman | marque hors ligne les workers et files muets | PREFECT_SERVER_SERVICES_FOREMAN_ENABLED (défaut) | ON | | partie « worker en ligne ? » de releve_ressources (flux_reel.py) |
| Nettoyage des annulations | finit les annulations en suspens | PREFECT_SERVER_SERVICES_CANCELLATION_CLEANUP_ENABLED (défaut) | ON | | |
| Expiration des pauses | expire les flux en pause trop longtemps | PREFECT_SERVER_SERVICES_PAUSE_EXPIRATIONS_ENABLED (défaut) | ON | | |
| Persistance des événements | garde le flux d'événements | PREFECT_SERVER_SERVICES_EVENT_PERSISTER_ENABLED (défaut) | ON | | |
| Évaluation des déclencheurs | fait tourner les Automations | PREFECT_SERVER_SERVICES_TRIGGERS_ENABLED (défaut) | ON | | |
| Enregistreur des tâches | enregistre les exécutions de tâches | PREFECT_SERVER_SERVICES_TASK_RUN_RECORDER_ENABLED (défaut) | ON | | |
| Santé du serveur | /api/health (vivant), /api/ready (prêt) | API | ON (canari blackbox sur /api/health) | | |
| Authentification de base | mot de passe sur l'API (serveur et clients) | PREFECT_SERVER_API_AUTH_STRING, PREFECT_API_AUTH_STRING | À ACTIVER | | |
| Protection CSRF | refuse les requêtes forgées | PREFECT_SERVER_API_CSRF_PROTECTION_ENABLED (défaut faux) | À ACTIVER | | |
| CORS | origines permises | PREFECT_SERVER_API_CORS_ALLOWED_ORIGINS | à vérifier | | |
| Télémétrie anonyme | envoi d'usage à Prefect | PREFECT_SERVER_ANALYTICS_ENABLED | à vérifier | | |
| Pool de travail type process | lance chaque exécution en processus local | pool « eau » (deployer_flux.py) | ON | | |
| Pool type docker (prefect-docker) | lance chaque exécution dans un conteneur | `prefect work-pool create --type docker` | À ACTIVER | | |
| Pools push et gérés (managed) | exécution serverless ou chez Prefect | | SANS OBJET | Prefect Cloud seulement | |
| Modèle de tâche de base (base job template) | variables d'environnement, commande, dossier par pool | `--base-job-template`, job_variables | À ACTIVER | | |
| Limite de concurrence du pool | plafond d'exécutions par pool | `prefect work-pool set-concurrency-limit` | À ACTIVER | | |
| Files de travail (work queues) | une file par machine + file commune | --work-queue tour --work-queue commun | ON | | |
| Priorité et limite par file | ordre de prise et plafond par file | `prefect work-queue create --priority --limit` | À ACTIVER | | partie « placement » de choisir() (flux_reel.py), avec Nomad |
| Pause et reprise d'un pool ou d'une file | arrêt propre de la prise de travail | CLI, actions d'Automation | À ACTIVER | | |
| Worker, limite de concurrence | chaque machine tire selon sa capacité | `--limit 4` (tour) | ON | | |
| Worker, préchargement | regarde en avance les exécutions planifiées | `--prefetch-seconds`, PREFECT_WORKER_PREFETCH_SECONDS | à vérifier (défaut) | | |
| Worker, sonde de santé | serveur HTTP de santé du worker | `--with-healthcheck` | À ACTIVER | | preuve RÉPOND du worker (aujourd'hui lue par releve_ressources) |
| Worker, politique d'installation | installe les paquets du type de worker | `--install-policy` | à vérifier | | |
| Battements des exécutions (heartbeats) | un événement toutes les 180 s par flux en cours | PREFECT_FLOWS_HEARTBEAT_FREQUENCY (défaut 180 s depuis 3.6.22) | ON (défaut) | | |
| Détection des flux zombies | Automation proactive : pas de battement, état Crashed | Automation `Posture.Proactive` + ChangeFlowRunState | À ACTIVER | | |
| Déploiements déclaratifs prefect.yaml | nom, entrypoint, paramètres, pool, file, horaires, déclencheurs, limites, étiquettes | prefect.yaml + `prefect --no-prompt deploy --all` | À ACTIVER | | deployer_flux.py, partie déploiement de canari_prefect.py et fuites_depot.py |
| Étapes pull | set_working_directory, git_clone, pip_install_requirements, run_shell_script | section pull de prefect.yaml | À ACTIVER | | copie des fichiers de flux par Ansible vers chaque machine (garde Ansible si voulu) |
| Étapes build et push | image Docker (prefect-docker), envoi vers un stockage | sections build, push | SANS OBJET | code lu sur disque ou cloné, pas d'image à construire pour l'instant | |
| Gabarits de prefect.yaml | sorties d'étapes, blocs, variables, variables d'environnement | `{{ step.x }}`, `{{ prefect.variables.x }}`, `{{ $ENV }}` | À ACTIVER | | |
| Ancres YAML | une définition partagée par plusieurs déploiements | `definitions`, `&nom`, `<<: *nom` | À ACTIVER | | boucle par file de deployer_flux.py |
| Horaire par intervalle | exécution toutes les N secondes | `schedules: - interval:` | ON (canari 600 s, témoin 3600 s, via .deploy(interval=)) | | |
| Horaire cron, fuseau | exécution à heure fixe, heure de Sherbrooke | `schedules: - cron:`, `timezone: America/Toronto` | À ACTIVER | | lancement du flux reel par Hermes (chaine_reel_lancer.sh) |
| Horaire RRule | règles de récurrence riches | `schedules: - rrule:` | À ACTIVER | | |
| Pause d'un horaire | suspendre un déploiement sans le supprimer | `prefect deployment schedule pause`, actions | À ACTIVER | | |
| Limite de concurrence d'un déploiement | une seule exécution à la fois, ou annule la nouvelle | `concurrency_limit: {limit, collision_strategy: ENQUEUE ou CANCEL_NEW}` | À ACTIVER | | |
| Schéma des paramètres imposé | refuse des paramètres invalides | `enforce_parameter_schema` | À ACTIVER | | |
| Versions de déploiement | trace de quelle version tourne | `version` (gabarit, sha git) | À ACTIVER | | |
| Formulaires d'interface | champs validés pour lancer un déploiement | modèles pydantic des paramètres | À ACTIVER | | |
| SDK de déploiements généré | client typé pour appeler les déploiements | advanced/generate-custom-sdk | à vérifier | | |
| `serve()` | déploiements servis par un processus long sans pool | flow.serve | SANS OBJET | on passe par le pool « eau » et ses workers | |
| `prefect shell watch` et `serve` | commande shell vue ou servie comme flux | CLI prefect shell | à vérifier | serve passe par un processus servi, pas par un worker du pool (doc muette, à vérifier) | |
| run_deployment | lancer un déploiement depuis un flux, attendre le résultat | `prefect.deployments.run_deployment` | ON (lancer_sur, flux_reel.py) | | |
| Sous-flux, .submit, .map, futures | enchaîner et paralléliser des tâches | SDK | ON (en partie) | | |
| Exécuteurs de tâches (task runners) | fils, processus, Dask, Ray | ThreadPoolTaskRunner (défaut), prefect-dask, prefect-ray | à vérifier | | |
| Tâches de fond | `task.delay()` + `prefect task serve` | SDK, CLI | À ACTIVER | | |
| Reprises (retries) | relance après échec, délai, aléa, condition | `retries`, `retry_delay_seconds`, `retry_jitter_factor`, `retry_condition_fn` | ON (retries=1 sur les 3 muscles) | | |
| Délai maximum | coupe une tâche ou un flux trop long (TimedOut) | `timeout_seconds` | À ACTIVER | | délais codés à la main dans flux_reel.py (subprocess timeout) |
| Cache INPUTS | même entrée = pas de nouvel appel | `cache_policy=INPUTS` | ON (3 muscles) | | squelette : appel de modèle répété |
| Autres politiques de cache | DEFAULT, TASK_SOURCE, FLOW_PARAMETERS, NO_CACHE, combinaisons + et - | `cache_policy` | À ACTIVER | | |
| Expiration du cache | durée de validité d'une entrée | `cache_expiration` | À ACTIVER | | |
| Clé de cache sur mesure | `cache_key_fn` | SDK | SANS OBJET | INPUTS suffit ; une fonction de clé serait du code maison | |
| Isolation du cache | SERIALIZABLE avec verrou fichier ou Redis | `.configure(isolation_level=, lock_manager=)` | À ACTIVER | | |
| Résultats persistés | résultats gardés sur disque, cache possible | PREFECT_RESULTS_PERSIST_BY_DEFAULT=true, `persist_result=True` | ON sur la tour ; VPS et portable à vérifier | | |
| Stockage et sérialiseur des résultats | bloc de stockage, format | `result_storage`, `result_serializer`, PREFECT_LOCAL_STORAGE_PATH | à vérifier (défaut local) | | |
| Transactions | reprise sans refaire ce qui est fini, retour arrière | `with transaction(key=...)`, on_commit, on_rollback | À ACTIVER (décidé ligne 271) | | |
| États et crochets d'état | on_completion, on_failure, on_crashed, on_cancellation, on_running | décorateurs | À ACTIVER | | |
| Annulation | annuler une exécution en cours | CLI, interface, action | ON (natif) | | |
| Flux interactifs | pause ou suspension en attente d'une réponse dans l'interface | `pause_flow_run`, `suspend_flow_run(wait_for_input=...)`, RunInput | À ACTIVER | | « publication après le oui d'Ocyan » (étape 10 de flux_reel.py) |
| Envoi et réception d'entrées | messages entre flux en cours | `send_input`, `receive_input` | À ACTIVER | | |
| Journalisation | log_prints, logger d'exécution, config logging.yml | `log_prints=True`, PREFECT_LOGGING_* | ON (log_prints) | | |
| Contexte d'exécution | nom, paramètres, machine de l'exécution courante | `prefect.runtime` | À ACTIVER | | `platform.node()` dans etape() |
| Artefacts | tableaux, markdown, liens, progression dans l'interface | `create_table_artifact`, `create_markdown_artifact`, `create_progress_artifact` | À ACTIVER | | fichiers etat/flux_reel/*.json et le rapport texte de flux_reel.py |
| Assets (`@materialize`) | suit les sorties et leurs dépendances | `prefect.assets` | à vérifier | doc muette sur la version libre | |
| Variables | réglages partagés lus par les flux et prefect.yaml | `prefect variable set`, `Variable.get` | À ACTIVER | | ressources.json lu par flux_reel.py |
| Blocs | configuration et secrets typés (Secret, Webhook, notifications) | `Block.save`, interface | ON (2 blocs CustomWebhookNotificationBlock) | | |
| Bloc Secret | secret chiffré lu par les flux | `prefect.blocks.system.Secret` | À ACTIVER | | lecture de ntfy.env à la main |
| Blocs de notification | Slack, Teams, Discord, webhook sur mesure, Apprise | `prefect.blocks.notifications` | ON (webhook sur mesure vers ntfy) | | |
| Blocs sur mesure | type de bloc propre | advanced/custom-blocks | SANS OBJET | ce serait du code maison | |
| Événements | chaque changement d'état devient un événement | flux d'événements | ON | | |
| Événements propres | émettre un événement depuis un flux | `emit_event` | À ACTIVER | | `pointer()` vers Gatus dans flux_reel.py |
| Automations, déclencheur d'événement | réagit à un événement ou à son absence | EventTrigger, Posture Reactive ou Proactive | ON (2 automatisations) | | |
| Automations, déclencheurs composés et en séquence | plusieurs événements, tous ou dans l'ordre | CompoundTrigger, SequenceTrigger | À ACTIVER | | |
| Automations, déclencheur de mesure | seuil sur durée, retard, taux de réussite | MetricTrigger | SANS OBJET | Prefect Cloud seulement (page event-triggers) | |
| Automations depuis un fichier | création et mise à jour déclaratives | `prefect automation create --from-file a.yaml`, `update --id --from-file` | À ACTIVER | | automations_prefect.py (partie automatisations) |
| Lecture d'une automatisation en YAML | export pour versionner | `prefect automation inspect --yaml` | À ACTIVER | | |
| Actions d'Automation (version libre) | annuler, supprimer, changer l'état, suspendre, reprendre, lancer un déploiement, pause ou reprise d'horaire, de pool, de file, d'automatisation, notification, appel de webhook | `actions:` | ON (send-notification) ; le reste À ACTIVER | | |
| Actions courriel et incident | `send-email-notification`, `declare-incident` | | SANS OBJET | Prefect Cloud seulement | |
| Déclencheurs de déploiement | lance un déploiement sur un événement, paramètres tirés de l'événement | `triggers:` dans prefect.yaml (event, compound), DeploymentEventTrigger | À ACTIVER | | enchaînement des étapes de flux_reel.py |
| Anti-rebond d'événements | un seul déclenchement pour une rafale | advanced/debouncing-events | À ACTIVER | | |
| Webhooks entrants | recevoir un événement externe (GitHub, etc.) | | SANS OBJET | Prefect Cloud seulement (page webhooks) | |
| SLA de flux | durée, fréquence, retard des exécutions | | SANS OBJET | Prefect Cloud seulement (page slas) | |
| Limites de concurrence globales | plafond de créneaux pour toute opération | `prefect gcl create`, `concurrency()`, baux, `strict` | À ACTIVER | | |
| Limites de débit | créneaux qui se libèrent avec le temps | `rate_limit()`, `slot_decay_per_second` | À ACTIVER | | garde de quota des appels Claude dans les muscles |
| Limites par étiquette | plafond de tâches par étiquette | `prefect concurrency-limit create <tag> N` | À ACTIVER | | |
| Exporteur Prometheus officiel | compte les fins d'exécution par flux, file, état | prometheus-prefect-exporter 5.3.0 | ON | | pousser des sondes Gatus depuis les flux |
| Helm (prefect-server, prefect-worker, exporteur) | pose sur Kubernetes | charts Helm | SANS OBJET | pas de Kubernetes chez nous | |
| Fournisseur Terraform | ressources Prefect déclarées (déploiements, horaires, autres) | PrefectHQ/terraform-provider-prefect | à vérifier | doc muette sur la version libre et la liste des ressources | blocs posés par automations_prefect.py |
| Serveur MCP Prefect | lecture des flux et exécutions par un agent | PrefectHQ/prefect-mcp-server | À ACTIVER (PROPOSÉ ligne 248) | | lecture de l'API à la main par Hermes |
| Résumés de journaux par IA | résumé des journaux d'une exécution | how-to-guides/ai/flow-run-log-summaries | à vérifier | | |
| prefect-shell | ShellOperation et shell_run_command : commande comme tâche suivie | paquet prefect-shell | À ACTIVER | | `claude()` (subprocess) et la lecture nvidia-smi de flux_reel.py |
| prefect-docker | pool docker, étapes d'image | paquet prefect-docker | À ACTIVER | | |
| prefect-github | bloc de dépôt GitHub pour la pull | paquet prefect-github | À ACTIVER | | |
| prefect-sqlalchemy | connexions SQL en bloc | paquet | SANS OBJET | aucune base SQL lue par un flux pour l'instant | |
| prefect-dask, prefect-ray | calcul distribué des tâches | paquets | SANS OBJET | la répartition entre machines est l'eau (Nomad) ; à revoir si une étape lourde le demande | |
| prefect-slack, prefect-email | notifications | paquets | SANS OBJET | ntfy est le seul canal d'alerte | |
| prefect-aws, -gcp, -azure, -kubernetes, -databricks, -snowflake, -dbt, -gitlab, -bitbucket | intégrations de plateformes | paquets | SANS OBJET | services non utilisés | |
| Transfert de ressources | copier pools, déploiements, blocs entre serveurs | how-to-guides/migrate/transfer-resources | à vérifier | | |
| Tests de flux | harnais de test officiel | `prefect_test_harness` | À ACTIVER | | les modes `--tester` de canari_prefect.py, deployer_flux.py, flux_reel.py, automations_prefect.py (vers tests/) |
| Plugins Prefect | extensions chargées par Prefect | advanced/plugins | SANS OBJET | ce serait du code maison | |

## Travaux maison que ce module peut reprendre

| pièce maison | fonctionnalité qui la remplace | preuve à obtenir |
|---|---|---|
| roles/verite/files/automations_prefect.py | Automatisations : fichier YAML du dépôt + `prefect automation create --from-file` puis `update --id --from-file` (idempotence par `prefect automation inspect --yaml`). Blocs ntfy : à vérifier, aucun moyen déclaratif lu dans la doc de la version libre (Terraform à vérifier). Variante sans bloc : alerte Prometheus sur `increase(prefect_flow_runs_terminal_total{state_type=~"FAILED\|CRASHED"}[5m])` vers ntfy par Alertmanager (le Late n'est pas un état final : à vérifier dans l'exporteur). | `prefect automation ls` montre les 2 automatisations identiques après 2 passages ; canari-prefect-automation vert |
| roles/production_flux/files/deployer_flux.py | prefect.yaml (un déploiement par file avec ancres YAML) + `prefect --no-prompt deploy --all` ; pool par `prefect work-pool create eau --type process` | `prefect deployment ls` identique avant et après retrait du script |
| roles/prefect_worker/files/canari_prefect.py | prefect.yaml : déploiements canari-<file> (`interval: 600`) et temoin-echec (`interval: 3600`) ; restent seulement les deux flux vides (un qui rend, un qui lève), sans logique, donc réglage ; le mode `--tester` part dans tests/ (prefect_test_harness) | canari-prefect vert sur 2 files dans l'heure après la bascule |
| roles/production_flux/files/flux_reel.py, enchaînement (permis) | `@flow reel`, tâches muscles avec `cache_policy=INPUTS`, `persist_result`, `retries` ; run_deployment ou déclencheurs de déploiement entre étapes ; horaire cron 05:30 America/Toronto dans prefect.yaml au lieu du cron de Hermes | une exécution reel planifiée par Prefect, visible dans l'interface |
| flux_reel.py, liste ETAPES et statuts « EN SERVICE / PAS EN SERVICE » | logique maison et contraire à la Règle 0 de la charte (statut écrit à la main) : à confier à Prometheus + Sloth + Backstage, rien dans Prefect | aucune ligne de statut écrite par le flux |
| flux_reel.py, `choisir()` et `charge_eau()`, `charge_node_exporter()` | logique de placement : Nomad (l'eau, [R-10]) ; côté Prefect, seulement files, priorités, `--limit` des workers et limites de concurrence ; la charge se lit dans Prometheus | aucune décision de placement dans le code du flux ; etat/eau.txt montre la charge répartie |
| flux_reel.py, `releve_ressources()` | foreman + `--with-healthcheck` des workers + état des pools et files (événements, Automations sur work pool status) ; lu par l'exporteur et Prometheus | worker hors ligne = événement Prefect et alerte, sans code |
| flux_reel.py, `claude()` et `etape("mesure_gpu")` | prefect-shell (ShellOperation) pour lancer la commande ; la mesure du GPU n'est pas du travail Prefect (exporteur GPU côté Prometheus, à vérifier) | |
| flux_reel.py, `pointer()` vers Gatus et fichiers etat/flux_reel/*.json | exporteur Prometheus de Prefect (états par flux) + artefacts Prefect (tableau markdown de l'exécution) | Gatus lit Prometheus, plus de pointeur appelé par le flux |
| flux_reel.py, `etat_claude()` (lecture de logs/claude.jsonl) | non couvert par Prefect : Langfuse (traces des appels) | |
| flux_reel.py, étape 10 « après le oui d'Ocyan » | `suspend_flow_run(wait_for_input=...)` : le flux attend sa réponse dans l'interface, sans infrastructure retenue | |
| roles/prefect_worker/files/fuites_depot.py (partie déploiement seulement) | prefect.yaml, même méthode que canari_prefect.py ; sa logique propre n'a pas été lue ici | à vérifier |

## Ce que ce module ne fait pas

- Choisir la machine selon sa charge CPU : Prefect place par files et par limites de workers, il ne lit pas le CPU
  (doc workers et work pools). Travail de Nomad ([R-10]) ; la mesure est à Prometheus.
- Mesurer une machine (CPU, mémoire, GPU) : aucune métrique d'hôte dans Prefect ; node_exporter, windows_exporter.
- Recevoir un webhook externe, SLA, déclencheur de mesure, action courriel, incident : Prefect Cloud seulement
  (concepts/webhooks, concepts/slas, concepts/event-triggers, concepts/automations).
- Calculer les niveaux de la charte : aucune notion de niveau ou de SLO de module dans Prefect ; Prometheus + Sloth
  (voir la carte de Prometheus).
- Écrire des blocs de façon déclarative dans la version libre : non trouvé dans la doc lue (CLI automation oui, blocs
  non) ; Terraform à vérifier.
