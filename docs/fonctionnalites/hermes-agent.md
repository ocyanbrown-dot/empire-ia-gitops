# Carte des fonctionnalités : Hermes Agent

Règle [R-17] (Ocyan 18/12 21:37Z) : « Il suffit d'être assez proche des modules qu'on a déjà, puis de savoir exactement
toutes les fonctionnalités que les modules qu'on a déjà font vraiment. » Avant de chercher un nouveau module ou de
déclarer un trou, on cherche ici si un module qu'on a déjà fait le travail.

- Module : Hermes Agent, dépôt NousResearch/hermes-agent, ligne du registre 1 (et 2, 44, 49, 105, 125 à 129, 307, 341)
- Version figée : aucune dans ce dépôt. Hermes s'installe et se met à jour par son propre outil sur le VPS ; le registre
  cite v0.23.2 (README lu, ligne 258) et v0.22.5 (ligne 307). Version réelle du VPS à vérifier (`hermes --version`).
  Ce qui est réglé chez nous vient de roles/hermes_config/defaults/main.yml, roles/hermes_plugins et
  roles/production_flux/tasks/main.yml.
- Sources lues (doc officielle hermesagent.com, vers où redirige hermes-agent.nousresearch.com) : features/overview,
  features/hooks (anglais, copie tronquée à 120 000 caractères, et zh-Hans pour la section Shell Hooks),
  features/cron, features/kanban, user-guide/security, developer-guide/middleware ; marketplace/jev-effort-router ;
  NVIDIA NeMo Relay (page Hermes) ; NVIDIA NeMo Guardrails (hooks server) ; agentgateway (prompt guards, standalone
  1.7.x) ; LiteLLM (litellm_content_filter). Le code amont (agent/shell_hooks.py) n'a pas pu être lu : accès GitHub
  refusé à cette session.
- Lu le : 18/12/2026, par : sous-agent de la session de cartes des fonctionnalités

## Fonctionnalités

| fonctionnalité | ce qu'elle fait | réglage (fichier ou clé) | état | raison si OFF ou SANS OBJET | travail maison qu'elle peut remplacer |
|---|---|---|---|---|---|
| Passerelle (gateway) | process permanent : messageries, dispatcher kanban, cron | `hermes gateway`, `platforms.*` | ON (registre 1, 49) | | |
| Plateforme WhatsApp | canal manuel d'Ocyan vers Hermes | `platforms.whatsapp` | ON (registre 49) | | |
| Plateformes qqbot, weixin | messageries chinoises | plugins | à vérifier | registre 129 : « retirer », décision d'Ocyan 23:31 | |
| Plateforme webhook | une requête HTTP entrante ouvre une session ; ces sessions suivent `approvals.unattended_mode` | `platforms.webhook` (route « alertes », rôle hermes_config) | ON (19/12, lot squelette 8) | | gate_heartbeat.sh, chaine_reel_rouges.sh, approfondissement_sujet.sh (réveil par Alertmanager ou une Automation Prefect au lieu d'un script de garde) |
| API Server | point HTTP compatible OpenAI (/v1, /api/sessions) | `gateway.api_server.enabled` | OFF | registre 44 : section sans `enabled: true` ; décidé, pas encore posé | canal Claude vers Hermes (ligne 89, déjà rejetée) |
| Cron : planification | tâches en langage naturel ou expression cron, fuseau, rattrapage | `hermes cron create`, `--timezone`, `--catch-up`, `--grace-minutes` | ON | | |
| Cron : `--no-agent` | lance un script et livre sa sortie, zéro appel de modèle | `--script <f> --no-agent` | ON (chaine-reel-lancer, squelette-compte) | | ne remplace pas le script : il l'exécute |
| Cron : porte de réveil | dernière ligne `{"wakeAgent": false}` = pas d'appel de modèle ; `context` passé au réveil | `--script` | ON (heartbeat-ame, gate_heartbeat.sh) | | la porte demande un script : le script reste maison |
| Cron : `monitor_script` | réveille le modèle seulement quand la sortie du script change | `--monitor-script` | ON (approfondissement, chaine-reel-reparer en pause) | | idem, le script reste maison |
| Cron : `monitor_url` | surveille une URL et réveille sur changement | clé `monitor_url` (drapeau et mode de comparaison non trouvés dans la page lue : à vérifier) | À ACTIVER | | approfondissement_sujet.sh si une URL de Gatus ou de Prometheus donne une sortie stable (à vérifier : la réponse de Gatus contient des heures) |
| Cron : `[SILENT]`, `[CRON_FAILURE]` | ne livre rien si tout va bien ; marque le run en échec | sortie du script | à vérifier | | |
| Cron : `context_from`, skills par tâche, modèle par tâche | enchaîne des tâches, attache des skills, fixe le modèle | `--skill`, `--model`, `--provider`, `context_from` | à vérifier | | |
| Cron : pause et reprise | met une tâche en pause sans la supprimer | `hermes cron pause/resume` | ON (`production_flux_pauses`) | | |
| Kanban : tableaux, tâches, liens parent-enfant | file de travail SQLite par tableau | `hermes kanban` | ON | | |
| Kanban : plafonds | une tâche à la fois, aucun nouvel ouvrier | `kanban.max_in_progress: 1`, `kanban.max_spawn: 0` | ON ([R-04]) | | |
| Kanban : décomposition automatique | découpe les tâches par un modèle auxiliaire | `kanban.auto_decompose`, `auxiliary.kanban_decomposer` | à vérifier | valeur non posée dans le rôle ; défaut true selon la doc | |
| Kanban : contrat de fin par PR | `kanban complete` refusé tant que les checks requis de la PR ne sont pas verts au SHA exact | `--completion-contract OWNER/REPO` ou URL de PR à la création, `metadata.published_pr` | À ACTIVER | | canari_final_kanban.py, branche kanban de empire-garde-sortie (« fait sans preuve ») |
| Kanban : juge des cartes objectif | `complete` et `request-review` refusés si le juge dit incomplet | cartes `--goal` | À ACTIVER | | idem, pour le travail sans PR (le juge est un appel de modèle ; si le juge échoue, la fin passe) |
| Kanban : tableau de bord | colonnes, couloirs par agent | `dashboard.kanban.*` | à vérifier | | |
| Skills | savoir chargé à la demande (SKILL.md) | `~/.hermes/skills` | ON | | |
| Skills : `external_dirs` | dossiers de skills en plus | `skills.external_dirs` (Pocock, Addy) | ON | | méthodes maison écrites en consignes |
| Skills : `index_desc_limit` | longueur des descriptions dans l'index | `skills.index_desc_limit: 200` | ON | | |
| Skills : curator, revue tous les 10 tours | transforme un travail répété en skill | réglages du curator (à relire) | à vérifier | registre 105 : « À PROUVER » | squelette (appel répété devenu code) en partie |
| tool_search | les outils MCP passent par une recherche BM25 | `tools.tool_search` | à vérifier | registre 307 | |
| MCP (stdio et HTTP) | branche des serveurs MCP | `mcp_servers.<nom>` : command, args, url, enabled, lazy, connect_timeout, timeout | ON (rea, graphiti, github) | | appel_mcp.py (via github-mcp-server) |
| Mémoire native | MEMORY.md, USER.md entre sessions | `memory.memory_char_limit: 4000` | ON | | |
| Fournisseurs de mémoire | mémoire externe (Honcho) | `memory.provider` (clé à relire) | à vérifier | registre 3 : Honcho EN SERVICE selon le registre, branchement à vérifier | cerveau_entite (ligne 144) |
| Fournisseurs de modèles | voie GLM (ghost) et voie Claude | `providers.*`, `model` | ON (voie GLM active, `modele_actif: glm`) | | |
| Fournisseurs de secours | bascule auto vers un autre fournisseur | `fallback_providers` | à vérifier | Ocyan 15/12 : « aucun fallback », sauf quota Claude plein | bascule_glm.py en partie |
| Plugin claude-subscription-directsdk (officiel) | voie Claude par l'abonnement ; refus avant usage facturé | `plugins.entries...extra_usage: stop`, `extra_usage_reserve_percent: 98` | ON | | garde_ghost.py, budget_passerelle.py en partie (garde du quota Claude) |
| Tâches auxiliaires | modèle des tâches annexes (titres, compression, kanban) | `auxiliary.<tâche>` | ON | | |
| Credential pools | plusieurs clés en rotation | `credential_pool` (clé à relire) | SANS OBJET | une seule voie par fournisseur | |
| Prompt caching | cache de préfixe intégré | toujours actif | ON | | |
| Approbations : `approvals.deny` | motifs glob toujours bloqués, même en mode off | `approvals.deny` | ON (2 motifs, [R-04]) | | garde_main.py en partie (blocage de commandes) |
| Approbations : mode | smart (risque jugé par un modèle auxiliaire), manual, off | `approvals.mode` | à vérifier | | |
| Approbations : cron, sans tête, sessions sans humain | deny ou approve pour cron, `-q`, webhook et API | `approvals.cron_mode`, `single_query_mode`, `unattended_mode` | à vérifier | | |
| Liste blanche de commandes | réponses « toujours » gardées | `command_allowlist` | à vérifier | | |
| Liste noire de sites, SSRF | bloque des domaines et les adresses privées | `security.website_blocklist.*`, `security.allow_private_urls` | à vérifier | | |
| Bac à sable du terminal | docker, ssh, modal… | `terminal.backend` | à vérifier | la doc dit que les conteneurs sautent les contrôles de commandes dangereuses | |
| Crochets de passerelle | HOOK.yaml + handler.py, événements gateway:startup, session:*, agent:* | `~/.hermes/hooks/` | à vérifier | handler.py = code | |
| Crochets de plugin | pre_tool_call (block, approve, modify), pre_llm_call (contexte ou blocage), post_llm_call (observe), transform_llm_output (remplace la réponse), transform_tool_result, kanban_task_*, etc. | `ctx.register_hook()` dans un plugin Python | ON (empire-garde-sortie) | | aucune : un plugin à nous est maison |
| Crochets shell | les mêmes événements (liste VALID_HOOKS), déclarés en YAML, sortie JSON : `{"action":"block"}`, `{"decision":"block"}`, `{"context":"..."}` | `hooks.<événement>: [{matcher, command, timeout}]`, consentement `~/.hermes/shell-hooks-allowlist.json` ou `hooks_auto_accept` | ON (kanban_complete, ADR 0013, à vérifier) | | aucune seule : la commande lancée est un script ; seule une commande officielle (ex. nemo-relay) reste sans maison |
| Webhooks sortants | envoie les événements choisis vers une URL, signés | `hooks.outbound: [{url, events, secret_env}]` | À ACTIVER | | pointeur Gatus (gatus_pointer.sh) en partie, si Gatus ou Alertmanager lit ces événements (à vérifier) |
| Middleware | réécrit la requête LLM ou les arguments d'outil, enveloppe l'appel | `ctx.register_middleware()` en Python seulement | OFF | aucun middleware à configurer sans code ; NeMo Relay se charge par plugins.toml | jev_pre_llm.py seulement en écrivant du code (maison) |
| Délégation (delegate_task) | sous-agents à contexte isolé | outil delegate_task | ON (registre 63, 68 : preuve « Task Delegation ») | | CrewAI, smolagents (retirés) |
| Exécution de code (execute_code) | Python écrit par l'agent qui appelle les outils | outil | à vérifier | | |
| Checkpoints | instantané avant modification de fichiers, /rollback | réglage checkpoints | à vérifier | | |
| Fichiers de contexte | SOUL.md, AGENTS.md, CLAUDE.md chargés | `~/.hermes/SOUL.md` | ON (règles, focus, rappels, charte posés par Ansible) | | |
| Voix, mot d'éveil, TTS | parole en CLI et messageries | réglages voice | à vérifier | | |
| Navigateur | automatisation web | outils browser | à vérifier | | |
| Vision et génération d'images | analyse d'images, images FAL | outils vision, image_gen | à vérifier | | |
| Traitement par lots | prompts en parallèle, trajectoires | batch | SANS OBJET | pas d'usage décrit | |
| Intégration IDE (ACP) | Hermes dans VS Code, Zed | ACP | SANS OBJET | pas d'usage décrit | |
| Plugin langfuse (officiel) | traces de Hermes vers Langfuse | plugin | ON (registre 126) | | appels_repetes.py en partie (les traces y sont) |
| Plugin empire-glm | branche Hermes sur GLM | plugin à nous | ON (registre 125) | pièce maison (registre 125) | |
| Desktop et Webapp | appli de pilotage | registre 341 | DÉCIDÉ | | |

## Travaux maison que ce module peut reprendre

| pièce maison | fonctionnalité qui la remplace | preuve à obtenir |
|---|---|---|
| ~/.hermes/agent-hooks/garde_main.py | En partie : blocage de commandes par `approvals.deny` + `approvals.mode` + `command_allowlist` (config). Le reste du fichier n'est pas dans le dépôt : son contenu est à lire avant tout verdict. Pour une garde d'outil par règles en YAML ou CEL : NeMo Relay (crochets shell officiels écrits par `nemo-relay config hermes`) + serveur de crochets de NeMo Guardrails, qui ne gère que PreToolUse ; chaîne Hermes non décrite par NVIDIA, à vérifier. | commande interdite refusée par deny, avec un test rouge puis vert |
| ~/.hermes/agent-hooks/jev_pre_llm.py | En partie : demande destructive par les approbations ; preuve d'un « c'est fait » par le contrat de fin kanban et le juge objectif ; intention, urgence, date et heure : aucune fonction de config ; pre_llm_call et le middleware demandent un plugin ou un script (maison). Le plugin jev-effort-router du marketplace est d'un tiers (AlphaPerseii3000), routage de modèle seulement, envoie les messages à Requesty ou OpenRouter : ne convient pas. | à vérifier : le prompt système de Hermes contient-il déjà la date et l'heure |
| roles/hermes_plugins/files/empire-garde-sortie/__init__.py | En partie : branche kanban (fin sans preuve) = contrat de fin par PR et juge objectif. Règles r25 (finir par un identifiant), promesse, CoVe : aucune fonction de config dans Hermes (transform_llm_output = plugin ou script). Dans la passerelle : agentgateway garde de réponse regex (`llm.policies.guardrails.response`, reject ou mask) ou LiteLLM `litellm_content_filter` en `post_call` (BLOCK, MASK) : seulement des motifs interdits, pas de « doit contenir », et la voie Claude de Hermes (claude-subscription directsdk) ne passe pas par la passerelle. CoVe lit l'état des sondes : impossible par regex. | carte kanban fermée sans PR verte refusée |
| roles/production_flux/files/hermes/gate_heartbeat.sh | Plateforme webhook de Hermes réveillée par Alertmanager (unité en échec, sonde rouge) : config des deux côtés. Partie « cartes en retard » du kanban : non couverte. | une alerte crée une session Hermes, aucun réveil sans alerte pendant 24 h |
| roles/production_flux/files/hermes/approfondissement_sujet.sh | `monitor_url` sur une URL stable (à vérifier) ou webhook réveillé par Alertmanager | réveil seulement au changement |
| roles/production_flux/files/hermes/chaine_reel_lancer.sh | Hors Hermes : horaire du déploiement Prefect (`prefect.yaml`, schedules). Chaîne actuelle obsolète ([F-11]). | flow lancé par l'horaire Prefect |
| roles/production_flux/files/hermes/chaine_reel_rouges.sh | Hors Hermes : Automation Prefect (run en échec) vers le webhook de Hermes | Automation qui ouvre la session |
| roles/production_flux/files/hermes/squelette_compte.sh | Non couverte par Hermes ; le compte relève de Langfuse et du cache Prefect | |
| roles/hermes_plugins/files/canari/canari_final_kanban.py | Disparaît avec la garde qu'il prouve, si le contrat de fin kanban la remplace ; le canari devient une carte de test avec une PR rouge (sonde Gatus) | carte canari refusée chaque jour |
| roles/hermes_plugins/files/canari/flow_canari_garde.py | Idem ; enchaînement par un déploiement Prefect déclaré dans prefect.yaml | |

## Ce que ce module ne fait pas

- Aucune garde de sortie par config seule : transform_llm_output n'existe que comme crochet de plugin Python ou de script
  shell (page hooks, sections Plugin Hooks et Shell Hooks) ; la page security ne décrit aucune option qui valide ou
  réécrit la réponse finale ; le middleware se déclare seulement en Python (page middleware).
- Un crochet shell ne retire pas la maison : il lance une commande, et cette commande est notre script ; la seule
  exception propre est une commande d'un module officiel (nemo-relay).
- Les crochets kanban_task_* notifient après l'écriture en base et ne peuvent pas bloquer une transition (page kanban).
- Le serveur de crochets de NeMo Guardrails ne gère que PreToolUse (pas la sortie finale) et ne cite pas Hermes ; NeMo
  Relay se branche sur Hermes par crochets shell mais sa page ne dit pas si les gardes de NeMo Guardrails s'appliquent.
- Une garde de passerelle (agentgateway ou LiteLLM) ne voit que la voie GLM : la voie Claude de Hermes passe par le SDK
  de l'abonnement, pas par la passerelle.
