# Carte des fonctionnalités : LiteLLM, cache des réponses (exact Redis et sémantique)

Règle [R-17] (Ocyan 18/12 21:37Z) : « Il suffit d'être assez proche des modules qu'on a déjà, puis de savoir exactement
toutes les fonctionnalités que les modules qu'on a déjà font vraiment. » Avant de chercher un nouveau module ou de
déclarer un trou, on cherche ici si un module qu'on a déjà fait le travail.

- Module : LiteLLM proxy, fonction cache (types `redis` et `redis-semantic`), dépôt BerriAI/litellm, ligne du registre 52
  (moteur sémantique RedisVL, dépôt redis/redis-vl-python : ligne 286)
- Version figée : v1.114.0 (où elle est figée dans le dépôt : roles/passage_litellm/defaults/main.yml, image
  `ghcr.io/berriai/litellm` par empreinte ; Redis `redis:8.12-alpine` figé au même endroit). Dernière publiée sur PyPI
  le 19/12 : 1.114.2 (19/12 02:35 UTC) ; Renovate la proposera. Tout ce qui suit est lu dans le code de l'étiquette
  v1.114.0, sauf mention.
- Sources lues :
  docs.litellm.ai/docs/proxy/caching, /proxy/caching_semantic, /proxy/caching_controls, /proxy/caching_settings,
  /proxy/caching_redis, /proxy/redis_requirements, /caching/all_caches, /tutorials/prompt_caching (titre seulement) ;
  code à l'étiquette v1.114.0 (raw.githubusercontent.com/BerriAI/litellm/v1.114.0/) : litellm/caching/caching.py,
  litellm/types/caching.py, litellm/caching/redis_semantic_cache.py, litellm/proxy/caching_routes.py,
  litellm/proxy/litellm_pre_call_utils.py, litellm/constants.py, pyproject.toml ;
  notes de version Redis Open Source 8.0 (redis.io/docs/latest/operate/oss_and_stack/stack-with-enterprise/release-notes/redisce/redisos-8.0-release-notes/) ;
  PyPI litellm et redisvl (JSON) ; dans notre dépôt : roles/passage_litellm/templates/config.yaml.j2 et defaults/main.yml,
  roles/graphiti_tour/defaults/main.yml.
- Lu le : 19/12/2026, par : session squelette (Claude)

## Fonctionnalités

| fonctionnalité | ce qu'elle fait | réglage (fichier ou clé) | état | raison si OFF ou SANS OBJET | travail maison qu'elle peut remplacer |
|---|---|---|---|---|---|
| cache exact `redis` | une requête identique (hachage de toute la requête) déjà vue est servie depuis Redis sans appel au modèle | `litellm_settings.cache: true`, `cache_params.type: redis` (config.yaml.j2) | ON | | `distiller_appels*` pour les appels strictement identiques |
| durée de vie `ttl` | une réponse reste servable 86 400 s | `cache_params.ttl` = `passage_litellm_cache_ttl` | ON | | |
| plafond `max_messages` (défaut 4) | une requête de plus de 4 messages n'est ni cherchée ni écrite dans le cache, même exact ; `null` retire le plafond | `cache_params.max_messages` | À ACTIVER | non posé, donc défaut 4 : presque tout le trafic Claude Code et Hermes (bien plus de 4 messages par tour) passe à côté du cache exact. Cause probable des zéro réponses servies, à prouver. Pour un cache exact, la doc dit que tout changement de conversation est un raté, donc `null` est sans risque de vieille réponse | compteur maison des appels répétés (le cache exact les compterait lui-même) |
| partition par appelant `exact_cache_scope` | chaque clé (ou équipe) a son propre espace ; un appelant sans clé ni utilisateur n'est jamais mis en cache | `general_settings.exact_cache_scope` (défaut `key`) | ON | | |
| `namespace` | préfixe les clés Redis `<namespace>:<hash>` | `cache_params.namespace` | À ACTIVER | | compte des entrées du cache par `SCAN` sur le préfixe (mesure du squelette) |
| types d'appels couverts | chat, completions, embeddings, transcription, rerank, responses, `/v1/messages` Anthropic (14 types) | `cache_params.supported_call_types` (défaut complet) | ON | | |
| `excluded_call_types` | retire des types de la liste | `cache_params.excluded_call_types` (présent dans le code v1.114.0) | SANS OBJET | aucun type à retirer | |
| mode `default_on` | le cache s'applique à toute requête | `cache_params.mode` (défaut `default_on`) | ON | | |
| mode `default_off` + `use-cache` | le cache ne s'applique qu'aux requêtes qui le demandent | `cache_params.mode: default_off` ; requête `cache: {"use-cache": true}` | À ACTIVER | à poser seulement avec le cache sémantique (doc caching_semantic) | |
| contrôles par requête `ttl`, `s-maxage`, `no-cache`, `no-store`, `namespace` | l'appelant règle le cache pour une requête (champ `cache` du corps, `extra_body` du SDK) | corps de requête | À ACTIVER | le proxy les accepte déjà ; aucun appelant (tâche Prefect, Hermes) ne les envoie | délais de fraîcheur codés à la main dans les tâches |
| en-tête `Cache-Control` | depuis v1.112.0 lit seulement `no-cache` et `no-store` | en-tête HTTP | ON | | |
| en-tête `x-litellm-ignored-cache-controls` | liste les contrôles ignorés | réponse | ON | | |
| réglage par modèle | règles de cache propres à un modèle, et limites de ce qu'un client peut changer | `model_list[].litellm_params.cache`, `allowed_response_cache_overrides` | À ACTIVER | | |
| réglage par clé virtuelle | règles de cache attachées à une clé | `metadata.cache`, `allowed_cache_controls` sur `/key/generate` | SANS OBJET | les clés virtuelles exigent PostgreSQL ; ADR 0012 : clé maîtresse seulement | |
| en-tête `x-litellm-cache-key` | donne la clé de cache de la réponse | réponse | ON | | journal maison des appels déjà vus |
| trace `cache_hit` vers Langfuse | chaque appel journalisé porte `cache_hit` vrai ou faux | `success_callback: ["langfuse"]` | ON | | compteur maison de réponses servies par le cache |
| `GET /cache/ping` | vérifie que le cache répond (écrit et lit une clé sur Redis) | route du proxy | ON | | sonde maison de Redis (Gatus peut l'appeler) |
| `POST /cache/delete` | efface les clés listées (`{"keys": [...]}`) | route du proxy | ON | | |
| `GET /cache/redis/info` | infos des clients Redis du cache | route du proxy | ON | | |
| `POST /cache/flushall` | vide tout le cache | route du proxy | ON | présent ; ne s'appelle qu'avec le oui d'Ocyan (suppression de données) | |
| cache sémantique `redis-semantic` | sert la réponse d'une question proche (similarité cosinus des embeddings) | `cache_params.type: redis-semantic` | À ACTIVER | 4 conditions avant : (1) un modèle d'embedding dans `model_list` (aucun aujourd'hui ; candidat déjà en place : `nomic-embed-text` du conteneur honcho-ollama, graphiti_tour) ; (2) RedisVL dans l'image (`redisvl>=0.26.0,<1.0`, extra `extra_proxy` du pyproject ; versions 0.5.1 à 0.13 refusées) ; (3) moteur de recherche Redis chargé, voir la ligne suivante ; (4) un seul `type` par proxy (classe `Cache`), donc passer en sémantique retire le cache exact de ce proxy. Doc : « Semantic caching is designed for single-shot prompts. On multi-turn or agentic traffic it will replay stale responses. » | routeur sémantique maison et cache maison des presque-doublons |
| moteur de recherche Redis (Query Engine) | index vectoriel dont RedisVL a besoin | image `redis:8.12-alpine` | À ACTIVER | les notes Redis 8.0 disent que la recherche est incluse dans toutes les distributions, images Docker Alpine et Debian comprises, mais `redis-full.conf` est le fichier qui charge tout. À prouver sur passage-redis : `FT._LIST` répond sans erreur | |
| `similarity_threshold` | seuil de similarité pour servir | `cache_params.similarity_threshold` | À ACTIVER | pas de défaut dans le code ; exemples de la doc : 0.8 | |
| `redis_semantic_cache_embedding_model` | modèle d'embedding (nom de `model_list`) | `cache_params` (défaut code `text-embedding-ada-002`) | À ACTIVER | | |
| `redis_semantic_cache_index_name` | nom de l'index RedisVL | `cache_params` | À ACTIVER | | |
| `semantic_cache_embedding_timeout` | abandon de la recherche après N s, la requête part au modèle | `cache_params` ou `SEMANTIC_CACHE_EMBEDDING_TIMEOUT_SECONDS` (5 s) | À ACTIVER | | |
| `semantic_cache_embedding_max_input_tokens` | tronque le texte avant l'embedding | `cache_params` | À ACTIVER | | |
| `semantic_cache_scope` | `key` (défaut) ou `end_user` | `cache_params` | À ACTIVER | | |
| en-tête `x-litellm-semantic-similarity` | score de la réponse servie ; 0.0 si l'embedding a expiré | réponse | À ACTIVER | vient avec le sémantique | |
| `valkey-semantic` | sémantique sur Valkey avec valkey-search | `type: valkey-semantic`, `valkey_semantic_cache_*` | SANS OBJET | notre cache est Redis 8, pas Valkey | |
| `qdrant-semantic` | sémantique sur Qdrant | `type: qdrant-semantic`, `qdrant_*` | SANS OBJET | aucun Qdrant dans la pile ; Redis 8 suffit | |
| `s3` | cache exact dans un seau S3 | `type: s3`, `s3_*` | SANS OBJET | Redis tient déjà le cache exact ; un seul type à la fois | |
| `gcs` | cache exact dans Google Cloud Storage | `type: gcs`, `gcs_*` | SANS OBJET | service payant hors maison | |
| `azure-blob` | cache exact dans Azure Blob | `type: azure-blob` | SANS OBJET | service payant hors maison | |
| `local` | cache en mémoire du processus | `type: local` | SANS OBJET | non partagé entre processus ; Redis déjà ON | |
| `disk` | ancien cache disque | `disk_cache_dir` | SANS OBJET | retiré : le code v1.114.0 écrit « the disk cache backend was removed » | |
| `default_in_memory_ttl`, `default_in_redis_ttl` | TTL distincts mémoire et Redis | `cache_params` | SANS OBJET | `ttl` unique suffit ; aucun besoin écrit | |
| grappe Redis | `redis_startup_nodes` ou `REDIS_CLUSTER_NODES` | `cache_params` | SANS OBJET | un seul Redis sur le bouclage | |
| Sentinel | `service_name`, `sentinel_nodes`, `sentinel_password` | `cache_params` | SANS OBJET | un seul Redis | |
| `socket_timeout` | délai par commande Redis | `cache_params.socket_timeout` (défaut 5 s) | ON | | |
| `max_connections` | taille du lot de connexions | `cache_params.max_connections` | SANS OBJET | un seul processus proxy, défaut suffisant | |
| `password_refresh` | relit le mot de passe à chaque connexion | `cache_params.password_refresh`, `REDIS_PASSWORD_REFRESH*` | SANS OBJET | mot de passe fixe, fichier 0600 | |
| SSL, IAM GCP, Entra ID Azure, IAM ElastiCache | connexion chiffrée ou par identité cloud | `ssl`, `gcp_*`, `azure_*` | SANS OBJET | Redis sur 127.0.0.1, aucun cloud | |
| `redis_flush_size` | taille des écritures groupées | `cache_params` | SANS OBJET | écritures groupées non utilisées | |
| `general_settings.coordination_redis` | Redis de coordination entre processus | `general_settings` | SANS OBJET | un seul processus | |
| `enable_redis_auth_cache` | cache des clés d'accès dans Redis | `litellm_settings` | SANS OBJET | clés virtuelles absentes (ADR 0012) | |
| injection du cache de consignes du fournisseur | pose `cache_control` Anthropic dans la requête | `cache_control_injection_points` (doc tutorials/prompt_caching) | SANS OBJET | Claude Code pose déjà ses propres points `cache_control` ; pour GLM, cache du fournisseur non vérifié derrière agentgateway | |
| page Cache Settings de l'interface d'admin | règle le cache dans l'interface | interface web | SANS OBJET | l'interface d'admin demande la base PostgreSQL (absente) | |

## Travaux maison que ce module peut reprendre

| pièce maison | fonctionnalité qui la remplace | preuve à obtenir |
|---|---|---|
| `distiller_appels*` (PIECES_MAISON.md : « appels répétés transformés en squelette ») pour les appels strictement identiques | cache exact `redis` avec `max_messages: null` | dans Langfuse, des traces `cache_hit = true` sur 24 h ; en direct, deux requêtes identiques : la 2e revient avec le même `x-litellm-cache-key` et sans appel au fournisseur |
| compteur maison des réponses servies par le cache (etat/squelette.txt, si un script l'écrit) | champ `cache_hit` journalisé dans Langfuse | requête Langfuse (Observations API v2) qui compte `cache_hit` sur la fenêtre, comparée au fichier |
| sonde maison de Redis | `GET /cache/ping` appelé par Gatus | sonde Gatus verte qui lit `status: healthy` |
| cache maison des presque-doublons (s'il existe) | `redis-semantic` en `mode: default_off`, demandé par `use-cache` seulement sur les tâches Prefect à un seul tour | `x-litellm-semantic-similarity` supérieur au seuil sur une question reformulée, et zéro réponse sémantique servie à Claude Code ou Hermes |

## Ce que ce module ne fait pas

- Il ne garde qu'un seul `type` de cache par proxy (classe `Cache`, caching.py v1.114.0) : pas d'exact et de sémantique en même temps dans le même processus.
- Il ne met pas en cache les routes de passage direct du fournisseur (`/anthropic/v1/messages`) ; seule la route `/v1/messages` du proxy l'est (doc caching_semantic).
- Il ne regroupe pas les appels répétés presque semblables pour les compter ni pour en faire du code : voir BERTopic (registre 584) puis DSPy + GEPA (registre 261).
- Le sémantique n'est pas fait pour le trafic d'agent : la doc dit que monter le seuil ne règle pas le rejeu de vieilles réponses, et que les `tool_calls` de l'assistant ne sont pas dans le texte comparé.
- Il ne fournit pas de modèle d'embedding : il en faut un dans `model_list` (le conteneur honcho-ollama de la tour en sert déjà un).

## Meilleur de sa catégorie (Ocyan 19/12 07:04Z)

« avant d'ajouter quoi que ce soit au registre, il faut s'assurer que ce soit le meilleur de sa catégorie ». Catégorie : cache sémantique devant les appels LLM. Lu le 19/12/2026 (étoiles : API de recherche GitHub ; versions : PyPI).

| module | étoiles | dernière version | licence | verdict |
|---|---|---|---|---|
| BerriAI/litellm (cache `redis-semantic`, moteur RedisVL) | 65 307 | 1.114.2 (19/12/2026) | MIT pour le cœur (GitHub affiche NOASSERTION : dossier enterprise à part) | retenu : déjà sur le VPS devant chaque appel, exact ON, sémantique au même endroit, traces Langfuse et en-têtes de preuve fournis |
| zilliztech/GPTCache | 8 244 | 0.1.44 (01/08/2024) | MIT | écarté : aucune version publiée depuis août 2024 ; demanderait une 2e porte devant LiteLLM |
| redis/redis-vl-python (RedisVL seul, `SemanticCache`) | 437 | 0.35.0 (15/12/2026) | MIT | gardé comme moteur, pas comme module : c'est déjà lui que LiteLLM appelle ; l'utiliser seul demande du code de colle maison |
| vcache-project/vCache | 86 | non publiée sur PyPI | non indiquée (NOASSERTION) | écarté : projet de recherche, dernier push 30/07/2026 |
