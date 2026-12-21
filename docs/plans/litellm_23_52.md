# Plan de mise en service : LiteLLM (modules 23 et 52 de docs/SLO_MODULES.json)

Écrit le 19/12/2026 (session Claude sur la tour, en mode poussé). Point du focus servi : [F-06] (tous les modules EN SERVICE),
socle de [F-17] (« LiteLLM porte + cache »). Ce plan ne porte aucun niveau : le niveau se lit seulement dans Prometheus
(`empire:module:niveau{numero=~"23|52"}`, http://localhost:9095), avec l'heure de la mesure (charte, règle 7).

- 23 : proxy LiteLLM, passage obligé (127.0.0.1:4000 sur le VPS, rôle `passage_litellm`, tag `passage`).
- 52 : routeur LiteLLM et cache Redis (même proxy, même rôle ; objectif Sloth dans `slo/litellm.yaml`, rôle `verite`,
  tag `verite`).
- Poussée : `ansible-playbook -i inventory/hosts.yml site.yml --tags passage` (proxy) ou `--tags verite` (Prometheus et
  Sloth), jamais le playbook entier ([F-13], [R-06]).
- Erreurs connues : docs/erreurs_connues/passage_litellm.md (n° 1 à 17) et docs/erreurs_connues/verite.md (n° 27).
  Issues lues le 19/12 dans BerriAI/litellm, avec leurs commentaires.

## Étapes et preuve de chaque niveau

| Niveau | Preuve lue par Prometheus (fiche, champ « preuve ») | Ce qui la fait tenir |
|---|---|---|
| 2 INSTALLÉ | `count(up{job="litellm"})` | cible `litellm` (100.64.0.1:4000, relais du maillage) dans prometheus.yml (rôle verite) |
| 3 DÉMARRÉ | `count(up{job="litellm"} == 1)` | job Nomad `porte-litellm` lancé (nomad/jobs/porte-litellm.nomad.hcl), /metrics servi sans clé |
| 4 RÉPOND | `count(up{job="litellm"} == 1)` | collecte réussie toutes les 15 s |
| 5t travail (23) | objectif Sloth `litellm-passage-oblige` : budget > 0, aucune alerte page, `slo:sli_error:ratio_rate1h` présent | battement Gatus `passage-litellm-preuve` poussé toutes les 15 min (timer passage-preuve) |
| 5t travail (52) | objectif Sloth `litellm-cache-sert` : mêmes conditions | envois du canari servis par le cache Redis |
| 5c canari (23) | `increase(litellm_deployment_latency_per_output_token_count{model_group="canari-cache"}[1h]) > 0` | job Nomad `canari-cache-litellm`, toutes les 10 min |
| 5c canari (52) | `increase(litellm_cache_hits_metric_total{model="canari-cache"}[1h]) > 0` | même canari, 2e envoi et suivants servis par le cache |
| 5 | 5t et 5c verts sans interruption pendant toute la fenêtre de remontée (1 h, `empire:preuve:stable`) | rien à faire : ça tient, ou ça redescend |

## Étape 1 : installé et démarré (proxy, tag `passage`)

| Erreur connue | Source | Correctif |
|---|---|---|
| Proxy avec base de données qui ne démarre pas (`No module named 'prisma.builder'`) | BerriAI/litellm#54951 (fermée, corrigée en v1.113.0) | image figée en v1.114.0 ; notre proxy n'a pas de base de données |
| Migrations Prisma non jouées avec l'image non-root (cache du moteur Prisma non inscriptible) | BerriAI/litellm#18851 (fermée) | sans objet : pas de base de données |
| /metrics refusé (401) depuis la v1.85.0 | KEDB passage_litellm n° 13 | `require_auth_for_metrics_endpoint: false`, proxy sur 127.0.0.1, relais du maillage seulement |
| /metrics sans clé expose des données (risque, pas une panne) | BerriAI/litellm#24530 (ouverte) | /metrics joint seulement par le maillage privé (100.64.0.1), jamais publié |

## Étape 2 : répond (sondes)

| Erreur connue | Source | Correctif |
|---|---|---|
| /health/liveliness vert alors que les vraies requêtes bloquent | BerriAI/litellm#44049 (fermée) | le niveau 4 lit la collecte de /metrics, et le niveau 5 lit une vraie requête (le canari) |
| Sondes qui demandent l'en-tête de clé (`litellm_key_header_name`) | BerriAI/litellm#8795 (fermée) | sondes sans en-tête : notre version n'est pas touchée |
| /health/readiness en 503 pendant une panne de la base | BerriAI/litellm#34934 (fermée) | sans objet : pas de base de données |

## Étape 3 : mesures du travail (/metrics, tag `passage` puis `verite`)

| Erreur connue | Source | Correctif |
|---|---|---|
| Histogrammes absents de /metrics (v1.110 à v1.113) : `litellm_deployment_latency_per_output_token_count` disparaît | BerriAI/litellm#54391 (fermée, correctif #54393 dans v1.114.0) | image v1.114.0 figée (roles/passage_litellm/defaults/main.yml) |
| Compteurs qui montent et descendent avec plusieurs workers Uvicorn | BerriAI/litellm#10595 (fermée) | un seul worker (pas de `--num_workers` dans compose.yaml.j2) |
| Deux proxies sur un hôte qui partagent `PROMETHEUS_MULTIPROC_DIR` | BerriAI/litellm#42566 (fermée) | un seul proxy et pas de dossier multiprocessus |
| `litellm_cache_misses_metric` absent | KEDB passage_litellm n° 15 | total lu dans `litellm_deployment_latency_per_output_token_count` |
| Jetons comptés en double sur un succès du cache | BerriAI/litellm#51909 (ouverte) | aucune preuve ne lit les jetons ; l'issue confirme que `litellm_cache_hits_metric` monte à chaque succès du cache |

## Étape 4 : cache Redis et canari (tag `passage`, job Nomad `canari-cache-litellm`)

| Erreur connue | Source | Correctif |
|---|---|---|
| Cache local (en mémoire) au lieu de Redis quand `cache_params` n'a pas de `type` | BerriAI/litellm#26233 (fermée) | `type: redis` écrit dans config.yaml.j2 |
| Aucune requête de plus de 4 messages mise en cache | KEDB n° 5, BerriAI/litellm#49928 | `max_messages: null` |
| Redis en 503 après un enregistrement des réglages du cache dans l'interface (`ssl_check_hostname`) | BerriAI/litellm#34614 (fermée) | réglages du cache seulement dans config.yaml.j2, pas dans l'interface |
| Clé du cache sans séparateurs (faux succès possibles, jamais de faux manques) | BerriAI/litellm#59079 (ouverte) | le canari envoie un corps fixe, il n'est pas touché |
| Canari simulé refusé (401) sur une entrée anthropic/* | KEDB n° 14 | déploiement `openai/canari-cache` avec mock_response |

## Étape 5 : objectifs Sloth et niveau 5 (tag `verite`)

| Erreur connue | Source | Correctif |
|---|---|---|
| Budget de Sloth à NaN pendant 30 jours (fenêtre de 5 min sans événement) | KEDB verite n° 27, slok/sloth #231 et #657 | `> 0` sur chaque total (déjà dans slo/litellm.yaml) |
| Budget négatif juste après la naissance de l'objectif : la moyenne sur 30 j ne contient que les premiers envois, et le seul manque prévu (1er envoi de la période du cache) y pèse 1/N | KEDB passage_litellm n° 17 (constaté le 19/12) | aucun réglage à changer et rien à pousser : le budget redevient positif après une vingtaine d'envois du canari (environ 3 h 30), puis il faut une fenêtre stable d'1 h. On ne renomme pas l'objectif et on ne baisse pas le seuil pour passer plus vite |
| Passage obligé illisible faute de trafic de Hermes | KEDB n° 1 et n° 16 | une heure sans trafic ne pousse aucun battement (ILLISIBLE, pas rouge) |
| Traces Langfuse perdues (404) si `LANGFUSE_HOST` contient un chemin | BerriAI/litellm#43032 (ouverte) | `LANGFUSE_HOST` = hôte nu (passage_litellm_langfuse_url) |
| Langfuse SDK v4 obligatoire depuis la v1.104.0 | BerriAI/litellm#33383 (fermée) | Langfuse v4 auto-hébergé (KEDB n° 4) |

## Ordre de travail

1. Lire l'état : `empire:preuve:ok{numero=~"23|52"}`, `up{job="litellm"}`, `sloth_slo_info{sloth_service="litellm"}`, état du
   job Nomad `canari-cache-litellm`.
2. Prendre la première preuve à 0 ou absente, trouver sa cause dans ce tableau ou dans le dépôt officiel, puis la corriger
   dans le rôle concerné.
3. Pousser seulement ce tag (`passage` ou `verite`), puis relire la preuve.
4. Une fois 5t et 5c verts : attendre la fenêtre d'1 h et lire `empire:module:niveau`, avec l'heure.
