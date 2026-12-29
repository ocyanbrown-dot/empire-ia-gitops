## StackStorm (module 31) : pack empire sous GitOps + canari bout-en-bout (FOCUS point 3) — Refs #905

Le moteur StackStorm tourne déjà en service (job Nomad `stackstorm`, image st2-docker, épinglé tour), mais son
contenu métier — le pack `empire` (règles, actions, capteur `geste_nats`) — ne vivait QUE à la main dans
`/mnt/hdd/stackstorm/st2-docker/packs.dev/empire` sur la tour, **hors Git** : perdu si la tour était reconstruite.

Nouveau rôle `stackstorm_pack` : le pack est vendorisé byte-identique dans `roles/stackstorm_pack/files/empire/`
(règles, actions, capteur), **sans** les secrets `nats.token` / `nats.hote` (jamais commités). Il est déployé sur la
**tour seulement** dans `packs.dev` par `ansible.builtin.copy` **qui ne supprime rien** à la destination — les secrets
locaux, lus par le capteur à l'exécution, sont préservés intacts. La copie n'enregistre le pack
(`st2ctl reload --register-all`, conteneur `st2actionrunner` découvert par `docker ps`) que si elle a changé un
fichier (handler change-only).

Sonde de travail posée (la fiche 31 l'attendait, « sonde à poser ») : nouvelle règle webhook `empire.canari` →
`core.noop`, et canari Nomad `canari-stackstorm` (chaque heure, épinglé tour) qui **POST le webhook `empire.canari`**
avec l'en-tête `St2-Api-Key`, puis **vérifie qu'une NOUVELLE exécution `core.noop` est passée `succeeded`** — webhook
reçu → moteur de règles → exécuteur d'action, la vraie chaîne métier, pas un `st2web répond`. Relevé textfile
`empire_canari_stackstorm_ok` (collecteur node-exporter de la tour, comme `canari-osquery` #112), lu par la sonde Gatus
externe `canari-stackstorm` (vert seulement si OK **et** frais < 75 min) et par le SLO Sloth `stackstorm-travail`. La
clé `St2-Api-Key` est hors Git : variable Nomad `nomad/jobs/canari-stackstorm`.

Le capteur `roles/stackstorm_pack/files/empire/sensors/geste_nats.py` est repris byte-identique du pack déjà en
production (aucune ligne modifiée) : **Comportement inchangé** — c'est le même fichier qui tourne déjà, mis sous
version au lieu d'être réécrit. La couverture Molecule joue le rôle sur un no-op (le runner n'est pas la tour).

Au passage, le garde-fou `[R-28]` de `barrieres.yml` (lecture complète cachée d'ansible-lint) exemptait `site.yml`
seul : les playbooks de Molecule (`converge.yml`/`verify.yml`/`prepare.yml`) référencent eux aussi TOUS les rôles, donc
les linter en suivant les rôles lit tout le dépôt (faux positif, comme `site.yml`). Ils se lisent désormais comme
`site.yml` (`--exclude roles --exclude taches`, hors du compte du garde-fou) ; les rôles qu'ils appellent se vérifient
toujours eux-mêmes quand ils sont touchés. Le garde reste entier pour les cibles rôles/taches (aucune lecture affaiblie).
