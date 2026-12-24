# Bascule de Langfuse (module 34) du compose vers un job Nomad — runbook de déploiement

Écrit le 24/12/2026 (agent mega-fusion, chantier langfuse-nomad). L'IMPLÉMENTATION est dans le worktree ; ce runbook
donne les commandes LIVE que la session écrivain (Opus) exécute sur la TOUR. Ce plan ne porte aucun niveau : le niveau
se lit dans Prometheus (`empire:module:niveau{numero="34"}`).

## Ce que la bascule change (et ne change PAS)

- Langfuse tourne aujourd'hui en docker-compose sur la tour (projet `langfuse`, dossier
  `/mnt/hdd/docker-volumes/langfuse/compose`) : 7 conteneurs (web, worker, postgres:17, redis:7,
  clickhouse-server:26.3.62.3, minio chainguard, statsd-exporter v0.31.0).
- Après bascule : UN job Nomad `langfuse` (nomad/jobs/langfuse.nomad.hcl), UN groupe bridge, mêmes 7 tâches, MÊMES
  volumes Docker (`langfuse_langfuse_postgres_data`, `_clickhouse_data`, `_clickhouse_logs`, `_minio_data`,
  `_redis_data`), MÊMES images (figées par empreinte), contrainte tour.
- Adresses INCHANGÉES en aval : web sur `127.0.0.1:3100` et statsd-exporter sur `127.0.0.1:9102` (host_network
  `loopback` du client Nomad). Donc le tunnel SSH du VPS (Hermes, TABOU), `NEXTAUTH_URL`, la sonde Gatus `langfuse-web`,
  le canari `canari-langfuse` et le scrape Prometheus `job=langfuse` restent tels quels. Rien à toucher dans verite.
- Seul écart au compose : réseau partagé du groupe, les noms de service résolus par `extra_hosts` vers `127.0.0.1`, et
  MinIO déplacé de 9000 à **9190** (conflit avec le 9000 natif de ClickHouse dans un netns partagé). Les
  `LANGFUSE_S3_*_ENDPOINT` suivent (`http://minio:9190`). MinIO n'a aucun port hôte (comme le live : override
  `ports: !reset []`).

## Pré-requis (une seule fois)

1. Le client Nomad de la tour doit porter le `host_network "loopback"` (ajouté dans `roles/nomad/templates/nomad.hcl.j2`).
   Appliquer CIBLÉ tour, puis redémarrer l'agent Nomad de la tour (les allocations en marche survivent au redémarrage
   du client) :
   ```
   cd ~/empire-ia-gitops/<worktree>
   ansible-galaxy collection install -r requirements.yml
   ansible-playbook -i inventory/hosts.yml site.yml --tags nomad --limit tour -e gitops_controleur=tour
   # puis, sur la tour : sudo systemctl restart nomad  (vérifier: nomad node status -self | grep -i loopback absent du JSON
   #   n'est pas grave ; vérifier plutôt que les ports loopback se réservent au job run)
   ```
2. Vérifier l'empreinte CNI loopback présente : `nomad node status -self -json | grep loopback` → `plugins.cni.version.loopback`.
3. Publier un port sur `127.0.0.1` passe par un DNAT CNI portmap. Sur certains noyaux il faut `route_localnet` actif
   pour que le trafic local vers `127.0.0.1:3100` soit bien redirigé. Après le `nomad job run`, si `curl 127.0.0.1:3100`
   ne répond pas alors que l'alloc est saine, activer (réversible) :
   ```
   sudo sysctl -w net.ipv4.conf.all.route_localnet=1
   # pérenniser si besoin : /etc/sysctl.d/ (hors de ce chantier). Vérifier d'abord sans : souvent inutile.
   ```

## Bascule (ordre STRICT — jamais compose et Nomad ensemble sur les mêmes volumes)

La bascule est codée dans `roles/langfuse_nomad/tasks/bascule.yml`, jouée sous le tag `langfuse_bascule` (jamais au
passage ordinaire). Elle fait, dans l'ordre : sauvegarde fraîche → arrêt compose (conteneurs GARDÉS) → pose de la
variable Nomad → `nomad job run` → santé web → **preuve métier (trace OTLP postée puis RELUE)**.

```
cd ~/empire-ia-gitops/<worktree>
ansible-galaxy collection install -r requirements.yml
# (le play langfuse_nomad doit être branché dans site.yml — voir manifeste_partage ci-dessous)
ansible-playbook -i inventory/hosts.yml site.yml \
  --tags langfuse_bascule --limit tour -e gitops_controleur=tour
```

### Ou à la main (si on préfère piloter pas à pas sur la tour) :

```
cd /mnt/hdd/docker-volumes/langfuse/compose
mkdir -p /mnt/hdd/docker-volumes/langfuse/sauvegarde-bascule && STAMP=$(date +%Y%m%dT%H%M%S)
# 1) SAUVEGARDE (pendant que le compose tourne)
docker exec langfuse-postgres-1 pg_dumpall -U postgres | gzip > ../sauvegarde-bascule/postgres_$STAMP.sql.gz
docker exec langfuse-clickhouse-1 sh -c 'cd /var/lib/clickhouse && tar czf - metadata' > ../sauvegarde-bascule/clickhouse_metadata_$STAMP.tar.gz
cp .env ../sauvegarde-bascule/env_$STAMP.bak
# 2) ARRÊT compose (conteneurs GARDÉS, jamais « down -v »)
docker stop langfuse-langfuse-web-1 langfuse-langfuse-worker-1 langfuse-statsd-exporter-1 \
            langfuse-clickhouse-1 langfuse-minio-1 langfuse-redis-1 langfuse-postgres-1
# 3) VARIABLE Nomad des secrets (depuis le .env, jamais Git)
#    (la joue le rôle ; sinon, voir plus bas « pose manuelle de la variable »)
# 4) JOB Nomad
nomad job run -address=http://100.64.0.2:4646 nomad/jobs/langfuse.nomad.hcl
nomad job status -address=http://100.64.0.2:4646 langfuse
# 5) SANTÉ
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:3100/api/public/health   # 200
```

### Pose manuelle de la variable (si le rôle n'est pas joué)

Le `.env` ne va jamais dans Git. Le ranger dans la variable Nomad depuis la tour :
```
ENV=/mnt/hdd/docker-volumes/langfuse/compose/.env
APP_ENV=$(grep -vE '^\s*#|^\s*$' "$ENV")
get(){ grep -E "^$1=" "$ENV" | cut -d= -f2- | tr -d '"'\'''; }
nomad var put -address=http://100.64.0.2:4646 -force nomad/jobs/langfuse \
  app_env="$APP_ENV" \
  postgres_password="$(get POSTGRES_PASSWORD)" \
  redis_auth="$(get REDIS_AUTH)" \
  clickhouse_user="$(get CLICKHOUSE_USER)" \
  clickhouse_password="$(get CLICKHOUSE_PASSWORD)" \
  minio_root_user="$(get MINIO_ROOT_USER)" \
  minio_root_password="$(get MINIO_ROOT_PASSWORD)"
```

## PREUVE MÉTIER (vraie entrée -> vraie sortie, pas un 200)

Une trace OTLP postée sur le web, rangée par le worker (file `otel_ingestion`) dans ClickHouse, PUIS RELUE par l'API
publique. Codée dans bascule.yml ; à la main :
```
ENV=/mnt/hdd/docker-volumes/langfuse/compose/.env
PUB=$(grep -E '^LANGFUSE_INIT_PROJECT_PUBLIC_KEY=' $ENV | cut -d= -f2- | tr -d '"'\''')
SEC=$(grep -E '^LANGFUSE_INIT_PROJECT_SECRET_KEY=' $ENV | cut -d= -f2- | tr -d '"'\''')
TID=$(head -c16 /dev/urandom | od -An -tx1 | tr -d ' \n'); SID=$(head -c8 /dev/urandom | od -An -tx1 | tr -d ' \n')
NOW=$(date +%s)000000000
curl -s -u "$PUB:$SEC" -H 'Content-Type: application/json' -X POST \
  http://127.0.0.1:3100/api/public/otel/v1/traces \
  --data "{\"resourceSpans\":[{\"scopeSpans\":[{\"spans\":[{\"traceId\":\"$TID\",\"spanId\":\"$SID\",\"name\":\"bascule-nomad\",\"kind\":1,\"startTimeUnixNano\":\"$NOW\",\"endTimeUnixNano\":\"$NOW\"}]}]}]}"
# relire (le worker doit avoir rangé la trace dans ClickHouse) :
for i in $(seq 1 40); do
  curl -s -u "$PUB:$SEC" http://127.0.0.1:3100/api/public/traces/$TID | grep -q "$TID" && { echo "RELUE: $TID"; break; }
  sleep 5
done
```
Et la preuve pérenne (Prometheus, inchangée) — le canari toutes les 5 min + l'ingestion du worker :
```
# sur la tour (Prometheus 9095)
curl -s 'http://127.0.0.1:9095/api/v1/query?query=max_over_time(probe_success{job="canari-langfuse"}[1h])'
curl -s 'http://127.0.0.1:9095/api/v1/query?query=sum(increase(langfuse_queue_jobs_total{queue="otel_ingestion",type="completed"}[1h]))'
curl -s 'http://127.0.0.1:9095/api/v1/query?query=empire:module:niveau{numero="34"}'
```

## Retour arrière (rollback)

Aucune donnée supprimée ; l'ancien compose est seulement arrêté. Pour revenir :
```
nomad job stop -address=http://100.64.0.2:4646 -purge langfuse
docker start langfuse-postgres-1 langfuse-redis-1 langfuse-clickhouse-1 langfuse-minio-1 \
             langfuse-statsd-exporter-1 langfuse-langfuse-worker-1 langfuse-langfuse-web-1
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:3100/api/public/health   # 200
```
En cas de doute sur les données Postgres, restaurer depuis `sauvegarde-bascule/postgres_<STAMP>.sql.gz` dans un conteneur
neuf AVANT de relancer quoi que ce soit sur le volume.

## Parité à vérifier après bascule

| Point | Avant (compose) | Après (Nomad) | Vérif |
|---|---|---|---|
| web | 127.0.0.1:3100->3000 | idem (host_network loopback) | `curl 127.0.0.1:3100/api/public/health` = 200 |
| statsd | 127.0.0.1:9102 | idem | `curl 127.0.0.1:9102/metrics | grep langfuse_queue` |
| volumes | 5 volumes nommés | MÊMES volumes montés | `docker volume ls | grep langfuse_langfuse` inchangé |
| postgres | compte des traces/projets | ÉGAL (même volume) | `/api/public/projects` = même projet ; comptes ClickHouse égaux |
| canari | probe_success 5c | idem (web à la même adresse) | `empire:module:niveau{numero="34"}` reste à 5 |
| ancien | — | conteneurs compose ARRÊTÉS, gardés | `docker ps -a --filter label=com.docker.compose.project=langfuse` = Exited |

## Piège mémoire du web (connu, #730)

Le web (next-server) était tué par le noyau sous 1536m (pic 2042 Mio). Le job met `memory_max = 2560` et
`NODE_OPTIONS=--max-old-space-size=1024` (tas de Node sous la borne). Si le web redémarre en boucle après bascule,
regarder `nomad alloc logs <alloc> langfuse-web` et l'OOM (`nomad alloc status`).
