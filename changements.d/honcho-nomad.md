## 23/12 02:10Z : honcho, le compose de la tour passe en job Nomad (FOCUS point 3)

Le compose Honcho de la tour (`/mnt/hdd/vole/honcho`, 6 conteneurs lancés à la main hors Nomad : api, deriver, mcp,
database, redis, ollama) devient UN job Nomad `nomad/jobs/honcho.nomad.hcl`. [D-28] / #652 : tout service officiel passe
en job Nomad, l'ancien retiré après la preuve, données gardées. Aucune pièce maison ([F-22] : un `.nomad.hcl` d'image
officielle n'est pas maison).

Mesure avant tout (la foi ne suffit pas) : l'« image officielle `ghcr.io/plastic-labs/honcho:3.8.0` » du plan N'EXISTE
PAS (manifest 404 ; seul `:latest` répond). J'ai donc figé les images qui TOURNENT réellement (Honcho v3.8.0, git
`0be37c2`) : retag + push des trois images locales vers le registre maison de la tour `127.0.0.1:5000/empire-ia/honcho{,
-deriver,-mcp}:0be37c2`, et images amont `pgvector/pgvector:pg15`, `redis:8.2`, `ollama/ollama:latest` figées par
empreinte. Rebuild reproductible du mcp depuis la source officielle : `nomad/jobs/honcho-mcp-image.nomad.hcl`.

Méthode choisie (ordre et méthode à la session) : un seul groupe `bridge`, toutes les tâches partagent un netns et se
parlent sur `127.0.0.1` — le réseau privé du compose, sans exposer les ports internes (postgres, redis, ollama) sur
l'hôte. Seuls api (`:8000`, publié sur 10.77.0.5 comme avant) et mcp (`:3000`) sont publiés. `config.toml` est GARDÉ TEL
QUEL (bind lecture seule), y compris la route du modèle `http://172.20.0.1:15799/claude` ([deriver.model_config]) :
prouvée JOIGNABLE depuis le conteneur api (TCP ok + HTTP 403, identique au live ; c'est un tunnel SSH côté hôte, pas un
service managé — préservé, pas réparé). `extra_hosts = ["ollama:127.0.0.1"]` pour que l'embedding `http://ollama:11434`
du config.toml résolve dans le netns partagé.

Données gardées et réutilisées SUR PLACE, zéro copie : volumes Docker nommés `honcho_pgdata` / `honcho_redis-data` /
`honcho_lancedb-data` (montés `type=volume`, pas le bug de bind relatif de #707), binds `/mnt/hdd/vole/honcho/{config.toml,
.env,database/init.sql}` et `/mnt/hdd/vole/ollama`. Piège Postgres vérifié sur le live AVANT bascule : `PGDATA=/var/lib/
postgresql/data/pgdata` (sous-dossier), identique au compose — sinon un initdb dans un dossier vide aurait SIMULÉ une
perte totale. Secrets `.env` (2 clés LLM) montés en lecture seule, JAMAIS en git.

Avant la bascule : sauvegarde FRAÎCHE `/mnt/hdd/vole/honcho/backups/pre-nomad-fresh-<ts>/` (pg_dumpall 167 Mo + pg_dump
custom + config, `BACKUP_OK`), recompte avant. Bascule = `docker compose stop` (conteneurs GARDÉS, jamais `down`), le
réseau `honcho_default` et son gateway 172.20.0.1 survivent (tunnel modèle toujours 403). Retour en arrière = `nomad job
stop honcho` puis `docker compose start`. Épinglé à la tour (`node.unique.name == tour`, [F-25.2]) : données et Docker y
sont déjà. Prérequis CNI réutilisé du module StackStorm (plugins officiels dans `/opt/cni/bin`).

Même PR, tâche mesurée du même chantier : les réservations CPU de StackStorm, gonflées (4200 MHz réservés pour un pic
réel ~338 MHz sur 2 h), baissées à 2220 MHz (~1980 libérés pour placer Honcho sur la tour saturée en réservation, pas en
CPU réel ~45 %). `st2actionrunner` gardé à 500 (vraiment en rafale sous charge). StackStorm redéployé, resté `healthy`.

Vérification unique : déploiement Nomad `honcho` **healthy 1/1**, 6 tâches `running` stables, recompte dans la base Nomad
IDENTIQUE au backup (messages=2116, peers=59, sessions=946, workspaces=1, documents=39720 — zéro perte), api `/health`
200 sur 10.77.0.5:8000, `config.toml` joint avec la route modèle intacte et joignable, `ollama:11434` et `mcp:3000`
joignables depuis api. Réversible, rien de supprimé.
