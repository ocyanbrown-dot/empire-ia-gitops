# Erreurs connues : registre local d'images (distribution/distribution, image officielle « registry »)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT l'installation, selon docs/RAPPELS.md [R-15] et
docs/PLAN_MISE_EN_SERVICE.md section 5.1. Une ligne par panne qui peut nous toucher. Le registre tourne comme job Nomad
service (nomad/jobs/registre-images.nomad.hcl) sur 127.0.0.1:5000 de la tour, données sur le volume hôte dynamique
registre-images (nomad/volumes/registre-images.volume.hcl). Il reçoit l'image de Backstage construite par le job batch
backstage-image (docker buildx build --push) ; le job backstage la tire par « étiquette@sha256 ».

- Version figée : registry 3.1.4@sha256:5899cc96… (nomad/jobs/registre-images.nomad.hcl, local registre_image, annotation
  Renovate ; image qui garde des données : montée approuvée à la main, règle de renovate.json)
- Lu le : 18/12 23:00 ET (19/12 04:00Z), par : session GitOps (Claude), sous-tâche Backstage étape 2
- Sources lues :
  - issues : recherche GitHub (gh api search/issues, is:issue) ; distribution/distribution : « otel traces exporter
    localhost 4318 » (2), « http addr 127.0.0.1 listen » (28, 5 premiers titres), « prometheus debug metrics » (11,
    5 premiers), « garbage collection delete enabled » (28, 5 premiers), « filesystem storage permission denied volume »
    (9, 4 premiers), « push localhost http insecure » (39, 4 premiers) ; docker/buildx : « push insecure registry
    localhost http » (13, 4 premiers) ; hashicorp/nomad : « artifact destination alloc » (174, 4 premiers).
  - notes de version : première installation (3.1.4, dernière 3.x publiée le 19/12, relue par son binaire : « registry … v3 3.1.4 »)
  - doc lue : « Configuring a registry » (variables REGISTRY_*, section http.debug.prometheus), « Deploy a registry
    server » (registre HTTP accepté par Docker seulement sur 127.0.0.0/8), « Docker Registry HTTP API V2 »
    (HEAD /v2/<nom>/manifests/<étiquette>, en-tête Docker-Content-Digest)
  - essai local (19/12, Nomad 1.10.5 -dev, Docker 29.10.1) : volume mkdir créé, job registre-images servi sur
    127.0.0.1:5000 (GET /v2/ = 200), séries registry_* sur 127.0.0.1:5001/metrics, image de Backstage poussée par le
    job backstage-image, empreinte relue par HEAD (sha256:f9883ce1…, index OCI). Essai fait en 3.0.0, puis la 3.1.4
    figée ici relancée seule avec les mêmes variables : /v2/ = 200, 87 séries registry_*, aucune erreur au journal
  - failles connues : Trivy (job trivy) ne scanne pas encore les images Docker (docs/erreurs_connues/trivy.md, ligne 11)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Journal plein d'erreurs d'exportation de traces vers localhost:4318 | l'alpha de la 3.0 exportait des traces OpenTelemetry par défaut (#4270, fermée : titre lu, pas le texte) | 3.0.0-alpha.1 ; inconnu ensuite | possible : aucun collecteur OpenTelemetry sur la tour ; essai 3.1.4 du 19/12 : aucune erreur au journal avec le réglage | 2 | 4 | 1 | OTEL_TRACES_EXPORTER=none dans le job | tests/test_backstage_etape2.py | #4270 (titre, fermée) |
| 2 | Poussée refusée « http: server gave HTTP response to HTTPS client » | Docker n'accepte un registre sans TLS que sur 127.0.0.0/8 ou s'il est listé dans insecure-registries | toutes | oui si l'adresse change : un registre sur 100.64.0.2 serait refusé | 4 | 2 | 2 | registre en 127.0.0.1:5000, construction et Backstage sur la même machine (contrainte écrite avec sa raison) | tests/test_backstage_etape2.py (adresse 127.0.0.1:5000) | doc « Deploy a registry server », docker/buildx #2226 (titre) |
| 3 | Image perdue au redémarrage du conteneur (Backstage ne peut plus tirer son image figée) | stockage dans le conteneur sans volume | toutes | oui sans volume | 4 | 5 si mal monté | 2 | volume hôte dynamique registre-images monté sur /var/lib/registry (racine par défaut, REGISTRY_STORAGE_FILESYSTEM_ROOTDIRECTORY) ; jamais supprimé | tests/test_backstage_etape2.py | doc « Configuring a registry » (storage.filesystem) |
| 4 | Ramasse-miettes qui efface des couches encore utiles, ou rien du tout | garbage-collect et suppression de manifestes | toutes (#4703, #3851 ouvertes) | non : suppression éteinte (REGISTRY_STORAGE_DELETE_ENABLED laissé à false) et aucun garbage-collect lancé, règle « jamais effacer de données » | 4 | 1 | 3 | suppression éteinte, raison écrite dans le job | aucun | #4703, #3851, #4269 (titres, ouvertes) |
| 5 | Port 5000 ou 5001 déjà pris sur la tour (registre ne démarre pas) | Nomad ne connaît que les ports de ses propres allocations en réseau de l'hôte | toutes | possible : aucun service connu du dépôt sur 5000 ou 5001 de la tour (grep du dépôt, 19/12) | 3 | 1 | 3 | ports fixes réservés dans Nomad ; si vu : journal de l'allocation (bind: address already in use) | aucun | nomad #9421 (titre, ouverte) |
| 6 | Volume registre-images « unavailable » après un redémarrage de la tour : le registre (et donc la construction) ne se place plus | même panne que backstage-postgres | Nomad 2.1.1 | oui | 3 | 3 | 4 | aucun réglage dans le job ; si vu : redémarrer l'agent Nomad de la tour (backstage.md ligne 10). Backstage garde l'image déjà tirée dans Docker | aucun | nomad #28868 (lue, ouverte) |
| 7 | Sonde HTTP du service lancée des centaines de fois par minute | provider nomad en 2.1.1 | 2.1.1 (ouverte) | oui si un bloc check était posé | 2 | 5 | 2 | aucun bloc check (comme verite-sloth) ; la santé vient de l'état de la tâche et de la lecture de l'empreinte par le play | tests/test_backstage_etape2.py (pas de check) | nomad #28813 (lue, ouverte) |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
