## 22/12 : redis-cache (fiche 103) retiré — doublon mort du cache LiteLLM déjà en Nomad (FOCUS point 3, [D-24], [D-25])

Démystification d'un pot cassé laissé par la bascule LiteLLM→Nomad. Le conteneur docker autonome `redis-cache`
(127.0.0.1:6379), posé à la main (aucun rôle ni compose du dépôt ne le déployait), était la fiche 103 « Cache exact
LiteLLM ». Vérifié en direct sur le VPS le 22/12 :

- **vide** (DBSIZE 0), **sans persistance** (`--save ""`, volume vide), **aucun client** (0 connexion TCP établie sur
  6379 en 5 relevés ; `MONITOR` muet 6 s ; journaux muets depuis le 17/12), **aucune référence** dans le dépôt hors
  docs, ni dans agentgateway (`config_prod.yaml`), ni ghost, ni LiteLLM.
- La note « le 6379 à la porte GLM » (project-thread-s8qozj, 17/12) est **périmée** : la porte GLM est agentgateway
  (5798/5799), qui n'utilise aucun Redis.
- Sa fonction (cache exact des réponses LiteLLM) tourne déjà dans Nomad : sidecar **porte-redis** du job porte-litellm
  (127.0.0.1:6390), prouvé par `litellm_cache_hits_metric_total` qui monte (fiche 52, canari-cache).

Action : conteneur `redis-cache` **arrêté et gardé** (`docker update --restart=no` + `docker stop`, rien effacé,
6379 libéré) ; la porte LiteLLM et agentgateway vérifiés sains avant/après. Fiche 103 marquée `retire` (comme la
fiche 317), lignes de REGISTRE_MODULES et PLAN_MISE_EN_SERVICE mises à la vérité. Retour : `docker start redis-cache`.
