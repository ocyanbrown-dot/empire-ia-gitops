## 22/12 18:15Z : stackstorm, le compose st2-docker de la tour passe en job Nomad (FOCUS point 3)

Le compose `st2-docker` de la tour (`/mnt/hdd/stackstorm/st2-docker`, 16 conteneurs lancés à la main, hors Nomad) devient UN
job Nomad `nomad/jobs/stackstorm.nomad.hcl`. [D-28] : tout service officiel passe en job Nomad, l'ancien retiré après la
preuve, données gardées. Images officielles figées par empreinte (`stackstorm/st2*`, `mongo:4.4`, `rabbitmq:3.12`,
`redis:7.2`), aucune pièce maison ([F-22] : un `.nomad.hcl` d'image officielle n'est pas maison). Refs #652.

Méthode choisie (l'ordre et la méthode sont à la session) : un seul groupe en réseau `bridge`, donc toutes les tâches
partagent un même netns et se parlent sur `127.0.0.1` — exactement le réseau privé du compose, sans exposer les ports
internes (mongo, rabbitmq, redis, st2api…) sur l'hôte où ils entreraient en conflit (node_exporter tient 9100, un
docker-proxy 6379 et 9102). Seul st2web est publié, sur `:8686` (8080 de l'hôte déjà pris). La seule différence avec le
compose est une `st2.user.conf` qui pointe les services vers `127.0.0.1` au lieu des noms de service Docker.

Données gardées et réutilisées SUR PLACE, zéro copie : binds `/mnt/hdd/stackstorm/data/{mongo,rabbitmq,redis}` et volumes
Docker nommés `st2-docker_stackstorm-{keys,packs,packs-configs,virtualenvs,ssh}`. Avant la bascule : sauvegarde à froid
dans `/mnt/hdd/stackstorm/backups/pre-nomad-20261222/` (data.tgz + volumes.tgz + fichiers compose), compose `docker compose
stop` (conteneurs GARDÉS, jamais `down -v`). Retour en arrière = `nomad job stop stackstorm` puis `docker compose start`.
Épinglé à la tour (`node.unique.name == tour`, [F-25.2]) : données et Docker y sont déjà, les portables 1-4 n'ont pas Docker.

Prérequis réseau codifié dans `roles/nomad` : les plugins CNI officiels (`containernetworking/plugins` v1.6.2, empreinte
vérifiée) sont posés dans `/opt/cni/bin` là où Docker tourne (tour, VPS, WSL2). Nomad ne les fournit pas ; sans eux un job
`bridge` ne se place nulle part (empreinte `attr.plugins.cni.version.bridge` absente, cause du premier échec de placement le
22/12). Réutilisable par les prochaines piles multi-conteneurs (Honcho, Langfuse). Réversible.

Vérification unique : déploiement Nomad `successful`, 16 tâches `running` stables (0 redémarrage), st2web répond 200
(`<title>StackStorm Web UI</title>`) sur `:8686`, st2api vivant (401 sur `/`, 404 sur `/api/v1/`) via le netns partagé —
le même signal de santé que la sonde `st2-web` existante.

Reste sur #652 (hors de cette bascule) : la sonde Gatus `canari-stackstorm` du module 31 (SLO `slo/stackstorm.yaml`, déjà
défini) ; elle lit l'API st2 et dépend d'un runbook canari + d'une règle horaire + d'une clé API côté st2.
