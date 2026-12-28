## 27/12 : session langfuse-nomad, Langfuse passe en job Nomad (FOCUS point 3)

Refs #239, registre 239. Troisième gros service migré après StackStorm (#715) et Honcho (#731) : le compose de la tour
(/mnt/hdd/docker-volumes/langfuse/compose, surcouches du rôle langfuse_tour) devient UN job Nomad, mêmes images, mêmes
volumes, mêmes données. Aucune pièce maison. Tout relevé en direct le 27/12 (docker inspect, docker stats, nomad node),
jamais recopié d'une note.

- nomad/jobs/langfuse.nomad.hcl : un groupe « bridge » (netns partagé), sept tâches Docker — postgres 17, redis 7,
  clickhouse-server 26.3, minio (chainguard), statsd-exporter v0.31.0 en prestart sidecars, puis web et worker. Images
  officielles figées « tag@sha256 » (empreintes live), vues par Renovate. Volumes Docker nommés
  langfuse_langfuse_{postgres,redis,clickhouse,minio}_data + clickhouse_logs repris par leur nom (jamais effacés).
  Contrainte « tour » (données + Docker là) avec sa raison écrite, qui écarte aussi le VPS ([F-18]).
- Secrets (mots de passe Postgres/ClickHouse/MinIO/Redis, clés, sel, NextAuth, S3) dans la variable Nomad
  nomad/jobs/langfuse, lus par nomadVar ; jamais dans Git (dépôt public). Le mot de passe Redis, argument du conteneur
  en compose, est rendu en fichier de conf depuis la variable.
- Réseau : web et worker gardent les noms de service de leur environnement (postgres/clickhouse/redis/minio/
  statsd-exporter), réécrits vers 127.0.0.1 dans l'environnement rendu (regexReplaceAll sur la variable Nomad) : Nomad en
  mode bridge IGNORE `extra_hosts` pointant vers la boucle locale (prouvé 27/12 ; honcho ne mappe que des IP réelles).
  Collision du port 9000 (ClickHouse natif vs MinIO S3) dans le netns partagé : ClickHouse natif déplacé en 19000
  (fragment config.d + CLICKHOUSE_MIGRATION_URL sur 127.0.0.1:19000), MinIO garde 9000, CLICKHOUSE_URL reste en HTTP 8123.
  Seuls web (3100->3000) et statsd (9102) publiés sur l'hôte, comme la surcouche du compose (override : tout le reste en
  `ports: !reset []`).
- Bornes de mémoire du rôle gardées (memory_max : web 2560, worker 900, clickhouse 1500, postgres 400, redis 200,
  minio 300 Mio). CPU taillé sur l'usage mesuré ; services stables plafonnés (cpu_hard_limit), gros services (web,
  worker, clickhouse) laissés burster sur le CPU réel libre (la tour est réservée à 90 % mais usée à 13 %).
- docs/erreurs_connues/langfuse_tour.md : les pannes connues de la bascule (collision 9000/netns, secret Redis en
  argument, résolution des noms de service par réécriture d'environnement avec le piège `.Value`, et le mode v4
  `events_only` : les traces OTLP vont dans events_full, pas dans la table héritée `traces`) ajoutées à la base vivante ([R-15]).
- tests/test_langfuse_nomad.py : neuf tests (forme du job, contrainte, images figées+Renovate, mêmes volumes jamais
  effacés, secrets hors de Git, réseau+port 9000, bornes mémoire, santé web, pannes connues) ; rouges sans le job,
  verts avec. `nomad job validate` OK ; `regles.py verifier` OK.

Bascule à la main par la session (jamais les deux à la fois sur les mêmes volumes) : `docker stop` des conteneurs
(gardés, jamais rm), sauvegarde fraîche, `nomad job run` ; retour = `nomad job stop langfuse` + `docker start`.

Preuve en direct (27/12) : déploiement Nomad réussi, les sept tâches « running » (0 redémarrage), web /api/public/health
→ 200. Tables héritées traces=0, observations=0, scores=1 (= référence d'avant bascule : aucune donnée perdue) ; la vraie
donnée v4 est dans events_full = 42169 lignes (volume ClickHouse repris), qui grossit avec du trafic réel (hermes-agent
via LiteLLM). Round-trip prouvé : une trace OTLP « preuve-migration-nomad » écrite par l'API puis relue dans events_full.
Le premier déploiement échouait sur le rendu du gabarit (« got dependency.NomadVarItem ») : `.web_env` est un NomadVarItem,
corrigé en `.web_env.Value` avant regexReplaceAll ; v2 réussi.
