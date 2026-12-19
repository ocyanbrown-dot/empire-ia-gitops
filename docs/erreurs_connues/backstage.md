# Erreurs connues : Backstage (backstage/backstage) et son PostgreSQL (docker-library/postgres)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT l'installation, selon docs/RAPPELS.md [R-15] et
docs/PLAN_MISE_EN_SERVICE.md section 5.1. Une ligne par panne qui peut nous toucher. Backstage tourne comme job Nomad
service (nomad/jobs/backstage.nomad.hcl) : un groupe, deux tâches Docker en réseau de l'hôte, PostgreSQL 18 en sidecar
prestart (127.0.0.1, port choisi par Nomad) et l'image officielle ghcr.io/backstage/backstage (127.0.0.1:7007, servi sur
le maillage par tailscale serve, rôle maillage_serve). Données sur le volume hôte dynamique backstage-postgres (tour).

- Versions figées : ghcr.io/backstage/backstage 1.55.2@sha256:68f2025a… et postgres 18.7@sha256:ee424c08…
  (nomad/jobs/backstage.nomad.hcl, locals backstage_image et postgres_image, annotations Renovate ; postgres sous
  approbation du tableau de Renovate, règle des images qui gardent des données)
- Lu le : 18/12 22:00 ET (19/12 03:00Z), par : session GitOps (Claude), sous-tâche Backstage par Nomad
- Sources lues :
  - issues : recherche GitHub (gh api search/issues, is:issue) ; backstage/backstage : « guest provider
    dangerouslyAllowOutsideDevelopment » (9), « ghcr.io/backstage/backstage image » (4), « Knex: Timeout acquiring a
    connection » (13), « file location catalog not refreshed » (19), « JavaScript heap out of memory backend » (7),
    « techdocs runIn docker spawn docker ENOENT » (2), « GITHUB_TOKEN environment variable missing config » (4),
    « MigrationLocked catalog startup » (3), « listen host 127.0.0.1 backend » (57, 5 premiers titres),
    « guest provider cannot be used outside of a development environment » (1) ; docker-library/postgres :
    « 18 PGDATA volume /var/lib/postgresql » (21, 5 premiers) ; hashicorp/nomad : « dynamic host volume mkdir » (20,
    5 premiers), « template file function sandbox docker » (9, 5 premiers), « host network docker static port » (239,
    5 premiers) ; backstage/community-plugins : « tech-insights new backend system jsonfc » (2). Texte lu pour
    backstage #37229, #37218, #24884, #29250 ; nomad #28868, #28832.
  - notes de version : aucune montée (première installation) ; dernière version de Backstage le 19/12 : 1.57.4 (#37229)
  - doc et code lus (dépôt backstage/backstage, branche master du 19/12) : .github/workflows/deploy_docker-image.yml
    (ce que contient l'image), packages/create-app/templates/default-app (backend, app-config.yaml,
    app-config.production.yaml, Dockerfile), plugins/auth-backend-module-guest-provider (refus hors développement),
    packages/backend-defaults rootHttpRouter (/.backstage/health/v1/readiness) ; CI du dépôt : PostgreSQL 14 et 18
    testés ; Nomad : nomad/structs/variables.go (64 Kio par variable), drivers/docker/driver.go (montages « volume »
    refusés sans volumes.enabled), nomad/host_volume_endpoint.go, client template.go (bac à sable des gabarits)
  - essais locaux (Nomad 1.10.5 -dev) : volume hôte dynamique mkdir créé puis 2e création refusée ; variable
    ?cas=0 : 200 puis 409 ; nomadVar lu par un gabarit ; gabarit des fiches rendu sur docs/SLO_MODULES.json :
    583 entités, toutes acceptées par les validateurs officiels de @backstage/catalog-model 1.7 (politiques par
    défaut et schémas Component, Group, System)
  - failles connues : Trivy (job trivy) ne scanne pas encore les images Docker (docs/erreurs_connues/trivy.md, ligne 11)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | L'image officielle n'est plus publiée depuis 1.55.2 (25/09) ; Backstage est en 1.57.4 | le workflow deploy_docker-image.yml échoue à chaque version depuis le 29/09 (correctif got, puis « Failed to replace env in config: ${NODE_AUTH_TOKEN} ») | 1.55.3 à 1.57.4 | oui : Renovate ne verra aucune montée tant que l'image n'est pas republiée, et les correctifs de 1.56 et 1.57 nous manquent | 3 | 5 | 2 | version figée 1.55.2@sha256 ; l'étape suivante (image construite avec Tech Insights et le plugin Prometheus, nécessaire de toute façon) suit les versions npm de Backstage | tests/test_backstage_nomad.py (image figée avec empreinte, vue par Renovate) | #37229 (lue, ouverte), #37218 (lue) |
| 2 | Personne ne peut entrer : « The guest provider cannot be used outside of a development environment » | l'image tourne en NODE_ENV=production et sa configuration de production garde « guest: {} » | depuis l'arrivée du refus dans le module invité | oui : c'est l'image officielle telle quelle | 4 | 5 | 1 | auth.providers.guest.dangerouslyAllowOutsideDevelopment: true (un seul utilisateur, maillage privé seulement, écoute 127.0.0.1) | tests/test_backstage_nomad.py (réglage présent) | code plugins/auth-backend-module-guest-provider/src/authenticator.ts et resolvers.ts (lus) |
| 3 | « Failed to connect to the database to make sure that 'backstage_plugin_app' exists » au démarrage | base absente ou pas encore prête | toutes | oui : PostgreSQL et Backstage démarrent dans la même allocation | 3 | 4 | 1 | PostgreSQL en sidecar prestart (démarre avant) ; bloc restart (10 essais en 30 min, 30 s entre deux) relance Backstage jusqu'à ce que la base réponde ; POSTGRES_HOST, PORT, USER, PASSWORD posés par gabarit | tests/test_backstage_nomad.py (prestart sidecar, restart) | #29250 (lue) |
| 4 | KnexTimeoutError « Timeout acquiring a connection. The pool is probably full » au démarrage | trop de plugins qui ouvrent leurs connexions en même temps sur une base lente | toutes | possible : la tour est chargée (plafond 85 %) | 3 | 2 | 3 | réglages par défaut (pool knex de chaque plugin) ; si vu : backend.database.knexConfig.pool, doc « Configuring Plugin Databases » | aucun (vu dans les journaux de l'allocation) | #19863 (titre), #28713 (titre) |
| 5 | « MigrationLocked: Migration table is already locked » : un plugin ne démarre plus | Backstage tué pendant ses migrations, le verrou knex reste posé | toutes | oui si Nomad le tue au premier démarrage | 4 | 2 | 3 | pas de check_restart sur la sonde (voir ligne 11) ; kill_timeout 30 s. Si vu : remettre is_locked à 0 dans knex_migrations_lock de la base du plugin (aucune donnée effacée) | aucun | #24284 (titre), #26546 (titre) |
| 6 | TechDocs ne construit rien dans l'image (« spawn docker ENOENT ») | techdocs.generator.runIn vaut docker par défaut, pas de Docker dans le conteneur | toutes | oui : l'image n'a pas Docker | 2 | 5 | 1 | techdocs.generator.runIn: local (mkdocs-techdocs-core déjà installé par le Dockerfile officiel) | tests/test_backstage_nomad.py | #13099 (titre), #9983 (titre) |
| 7 | Backstage tué par le manque de mémoire | tas de Node sans limite, collecte TechDocs pour la recherche | toutes | possible : 4,9 Gio libres sur la tour (17/12) | 3 | 2 | 2 | NODE_OPTIONS --max-old-space-size=1536, memory 1024 et memory_max 2048 (posé par Nomad) | tests/test_backstage_nomad.py (memory_max) | #27347, #23047, #20385 (titres) |
| 8 | Données écrites hors du volume avec PostgreSQL 18 (perdues quand le conteneur est recréé) | l'image 18 met PGDATA dans /var/lib/postgresql/18/docker ; un montage sur /var/lib/postgresql/data ne le couvre plus | 18 et plus | oui : nous prenons la 18 (testée par la CI de Backstage) | 5 | 5 si mal monté | 3 | volume monté sur /var/lib/postgresql, PGDATA laissé à sa valeur de l'image | tests/test_backstage_nomad.py (destination du montage) | docker-library/postgres #1370, #1400 (titres) |
| 9 | Dossier de données remis à root, PostgreSQL refuse de démarrer | propriétaire du dossier monté | 18 (ouverte) | possible | 3 | 2 | 2 | volume créé 0700 et 999:999 (utilisateur postgres de l'image) ; l'entrée de l'image corrige le propriétaire quand elle démarre en root | aucun | docker-library/postgres #1420 (titre, ouverte) |
| 10 | Après un redémarrage de la tour, le volume backstage-postgres reste « unavailable » et le job ne se place plus (« missing compatible host volumes ») | le client s'inscrit avant son premier battement, Nomad laisse ses volumes indisponibles | 1.11.3 et 2.1.1 (ouverte) | oui : nous sommes en 2.1.1 | 4 | 3 | 4 | aucun réglage possible dans le job ; si vu : redémarrer l'agent Nomad de la tour (il se réinscrit). Sonde backstage-catalogue (étape suivante) pour le voir | aucun | nomad #28868 (lue, ouverte) |
| 11 | check_restart tue la tâche pendant sa période de grâce | le provider nomad ignore check_restart.grace | 2.1.1 (ouverte) | oui si check_restart était posé : les migrations du premier démarrage prennent plusieurs minutes | 4 | 4 | 3 | aucun check_restart sur les services du job ; un plantage reste relancé par le bloc restart | tests/test_backstage_nomad.py (pas de check_restart) | nomad #28832 (lue, ouverte) |
| 12 | Gabarit des fiches en échec « lstat local: no such file or directory » | le bac à sable des gabarits refuse un chemin relatif pour la fonction file | toutes (essai 1.10.5) | oui : la tâche ne démarre pas si le chemin est faux | 4 | 2 | 2 | chemin absolu bâti avec le data_dir des clients (/opt/nomad/data) ; le test vérifie qu'il vaut celui de roles/nomad/templates/nomad.hcl.j2 | tests/test_backstage_nomad.py | essai local (Nomad 1.10.5 -dev), nomad client template.go (lu) |
| 13 | Port déjà pris sur la tour (Backstage ne démarre pas, EADDRINUSE) | Nomad ne connaît que les ports de ses propres allocations ; en réseau de l'hôte, un service hors Nomad peut tenir le port | toutes | possible pour 7007 ; écarté pour PostgreSQL (Langfuse tient 5432 sur la tour) | 3 | 2 | 3 | PostgreSQL sur un port choisi par Nomad ; 7007 fixe (adresse du maillage stable) | aucun (journal de l'allocation) | nomad #9421 (titre, ouverte) |
| 14 | GithubUrlReader garde une connexion ouverte par requête en échec | grosse réponse d'erreur de GitHub | jusqu'au correctif de #36829 | non : les fiches sont un fichier local (type file), aucune lecture d'URL GitHub | 2 | 1 | 3 | catalogue en emplacement « file », intégration GitHub sans jeton | aucun | #36829 (titre) |
| 15 | Fiche absente ou incomplète au catalogue | une entité refusée par le validateur (nom, annotation non textuelle) est écartée du catalogue | toutes | oui si une fiche a un champ non textuel | 3 | 2 | 3 | chaque champ passé par printf « %v » puis toJSON (toujours une chaîne), champ absent = chaîne vide ; nom module-<numéro> | essai local : 583 entités acceptées par @backstage/catalog-model 1.7 | validateurs officiels (lus et lancés) |
| 16 | Tech Insights et le plugin Prometheus absents | l'image officielle ne permet d'ajouter aucun plugin (étiquette de l'image) | 1.55.2 | oui : la charte veut les scorecards et le OUI/NON en direct | 4 | 5 | 1 | étape suivante : application create-app avec @backstage-community/plugin-tech-insights (1.7.0, 16/12) et @roadiehq/backstage-plugin-prometheus (3.4.1, 02/10), construite par un job Nomad batch, image figée ; retrievers de Tech Insights : #5798 et #2472 à relire avant | aucun encore | deploy_docker-image.yml (lu), community-plugins #5798, #2472 (titres) |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
