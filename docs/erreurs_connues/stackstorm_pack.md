# Erreurs connues : stackstorm_pack (StackStorm/st2, pack de contenu « empire »)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT l'installation, selon docs/RAPPELS.md [R-15] et
docs/PLAN_MISE_EN_SERVICE.md section 5.1. Une ligne par panne qui peut nous toucher.

Le rôle ne déploie pas le moteur StackStorm (déjà en service : job Nomad `stackstorm`, image st2-docker, épinglé tour).
Il met SOUS GITOPS le pack de contenu « empire » (règles, actions, capteur `geste_nats`) qui ne vivait qu'à la main
dans `/mnt/hdd/stackstorm/st2-docker/packs.dev/empire` sur la tour, et il enregistre le pack (`st2ctl reload
--register-all`). Les pannes connues portent donc sur le DÉPÔT et l'ENREGISTREMENT d'un pack, pas sur l'installation du
moteur.

- Version figée : image st2-docker du job Nomad `stackstorm` (nomad/jobs/stackstorm.nomad.hcl) ; le pack « empire » est
  du contenu, sans version de paquet propre. Le capteur et les règles sont vendorisés byte-identiques du pack LIVE déjà
  enregistré et fonctionnel (module #31 PROUVÉ bout en bout : webhook 202 + remédiation `remedier_unite` succeeded).
- Lu le : 29/12 15:55 ET, par : session GitOps (mégafusion, mono-écrivain)
- Sources lues :
  - le pack LIVE lui-même sur la tour (`/mnt/hdd/stackstorm/st2-docker/packs.dev/empire`) : pack.yaml, règles, actions,
    capteur — déjà enregistré et fonctionnel, donc chaque fichier vendorisé passe déjà la validation du moteur
  - déploiement LIVE : job Nomad `stackstorm` (bind `/mnt/hdd/.../packs.dev` -> `/opt/stackstorm/packs.dev`), conteneur
    `st2actionrunner` portant l'ID d'alloc Nomad, `st2ctl`/`st2` dans `/usr/bin`, API `http://100.64.0.2:8686`
  - doc st2 : enregistrement d'un pack (`st2ctl reload --register-all`, registre des packs, règles webhook `core.st2.webhook`)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | la copie efface les secrets `nats.token` / `nats.hote` posés à côté du pack (lus par le capteur à l'exécution) -> le capteur `geste_nats` ne se connecte plus à NATS | `ansible.builtin.copy` avec `src: empire/` effacerait un fichier de destination absent de la source s'il supprimait, ou `mode`/`owner` écraserait les perms des secrets | toutes | oui, c'est le piège central : les secrets ne sont PAS commités (jamais dans Git) mais doivent survivre au déploiement | 4 | 3 | 2 | `ansible.builtin.copy` NE supprime RIEN à la destination (pas de `delete`/`purge`), et aucun `mode`/`owner` n'est posé -> les secrets locaux sont préservés intacts | le capteur reste `running` (API `/v1/sensortypes` + process du conteneur) après un déploiement | pack live + doc ansible.builtin.copy |
| 2 | `st2ctl reload --register-all` échoue ou n'enregistre rien parce que le conteneur st2 n'est pas encore placé / pas prêt | le conteneur `st2actionrunner` porte l'ID d'alloc Nomad dans son nom et peut être absent (job non placé) ou en cours de démarrage | toutes | oui, le nom du conteneur change à chaque replacement de l'alloc | 3 | 3 | 2 | le handler découvre le conteneur par `docker ps -q --filter name=st2actionrunner | head -1` ; s'il est absent, il reporte proprement (`exit 0`) sans rougir ; `register-all` est idempotent (rejoué au prochain changement) | l'enregistrement renvoie un code non nul OU le canari bout-en-bout ne voit pas la nouvelle `core.noop` « succeeded » | déploiement live + doc st2ctl |
| 3 | un fichier de pack mal formé (pack.yaml sans `ref`/`version`, règle au YAML invalide) fait échouer l'enregistrement de TOUT le pack | `st2ctl reload --register-all` valide le pack entier ; une seule erreur bloque | toutes | faible : les fichiers repris sont byte-identiques du pack live DÉJÀ enregistré ; seul `rules/canari.yaml` est neuf | 3 | 2 | 1 | `rules/canari.yaml` est une règle webhook minimale (`core.st2.webhook` -> `core.noop`), du même modèle que les règles live déjà valides ; CI : `yamllint`/ansible-lint + le canari exige un enregistrement réussi | le canari bout-en-bout échoue (aucune `core.noop` « succeeded » après le webhook) | pack live + doc règles st2 |
| 4 | la règle webhook `empire.canari` ne crée pas l'endpoint `/api/v1/webhooks/empire.canari` (POST -> 404 au lieu de 202) | une règle `core.st2.webhook` n'enregistre l'URL du webhook que si elle est `enabled` et correctement enregistrée ; l'endpoint apparaît seulement après `register-all` | toutes | oui, c'est la condition même du canari (le POST attend 202) | 3 | 2 | 2 | la règle `canari.yaml` est `enabled: true` ; le canari attend explicitement HTTP 202 et écrit `_ok 0` sinon ; le handler relance `register-all` au moindre changement du pack | le canari écrit `empire_canari_stackstorm_ok 0` (POST != 202) -> endpoint Gatus `canari-stackstorm` rouge | doc st2 webhooks + canari |
| 5 | le pack est déposé dans `packs.dev` mais le moteur ne le charge pas (chemin hors du `packs_base_paths` de st2) | st2 ne lit que les dossiers de son chemin de packs ; `packs.dev` doit y être | toutes | non : le job Nomad `stackstorm` bind `/mnt/hdd/.../packs.dev` -> `/opt/stackstorm/packs.dev`, qui est déjà dans le chemin (le pack live y tourne) | 2 | 1 | 1 | déploiement inchangé (même dossier `{{ stackstorm_packs_dev }}` que le pack live déjà chargé) ; aucun changement du job st2 | le canari bout-en-bout échoue (la règle n'existe pas pour le moteur) | déploiement live |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
