### Intégration : Backstage étape 2, image construite avec Tech Insights (227) et le plugin Prometheus de Roadie (393), FOCUS point 3 ([F-19])

- Ocyan 18/12 18:13Z « Donc, j'ai dit oui à tout. » ; 19/12 02:32Z « c'est mieux d'être lancé avec Nomad. On veut pas
  loader encore une fois le VPS ». L'image officielle ghcr.io/backstage/backstage n'accepte aucun plugin et n'est plus
  publiée depuis 1.55.2 (backstage #37229).
- backstage/app : sortie de « npx @backstage/create-app@0.9.5 » (Backstage 1.58.0, nouveau système frontal), plus les
  plugins branchés : @backstage-community/plugin-tech-insights (+ backend, + jsonfc) et
  @roadiehq/backstage-plugin-prometheus (adaptateurs officiels convertLegacy*). Seul code ajouté : le module
  plugins/tech-insights-backend-module-fiche-empire, créé par « backstage-cli new » : un fait par champ de la fiche
  (annotation empire-ia/<champ>, valeur telle quelle) ; aucun récupérateur intégré ne lit une annotation, le README
  officiel demande ce module. Règles de la fiche complète : configuration (app-config.yaml, json-rules-engine).
- Tech Insights : 13 contrôles « Fiche : <champ> » et la porte « EN SERVICE permis (fiche complète) », même règle que
  policy/registre/fiche.rego. Essai local : même verdict que fiche_manquante() de compte_modules.py pour 581 modules sur
  581, 369 refusés. Les 3 récupérateurs intégrés sont allumés ; actions MCP de Tech Insights allumées.
- Plugin Prometheus : proxy /prometheus/api vers http://100.64.0.2:9095/api/v1/ (GET seulement). Le catalogue (job
  backstage) porte sur chaque module qui a sa sonde slo-<service> la même série OUI/NON que la sonde Gatus
  (prometheus.io/rule), et ses alertes SloBudget* (prometheus.io/alert, labels) : 22 modules aujourd'hui.
- nomad/jobs/registre-images.nomad.hcl : registre officiel (image registry 3.1.4@sha256), 127.0.0.1:5000 de la tour,
  volume hôte dynamique registre-images (nomad/volumes/, créé une fois par le play, jamais supprimé), métriques
  Prometheus allumées (127.0.0.1:5001), suppression éteinte (jamais effacer de données). Pourquoi un registre : une
  image construite chez nous n'a d'empreinte de dépôt qu'une fois poussée ; Docker n'accepte un registre HTTP que sur
  127.0.0.0/8 ; pousser vers ghcr.io demanderait un workflow GitHub Actions.
- nomad/jobs/backstage-image.nomad.hcl : job batch, hors VPS, sur la machine du volume du registre (raison écrite).
  Tâche « application » (image officielle node 24.24.0-trixie@sha256, prestart) : archive du dépôt au commit qui a
  changé backstage/app (NOMAD_VAR_app_commit), « yarn install --immutable && yarn tsc && yarn build:backend » (doc
  officielle). Tâche « image » (raw_exec, CLI Docker de la tour) : « docker buildx build -f packages/backend/Dockerfile
  --push » vers 127.0.0.1:5000/empire-ia/backstage:<commit>. Un échec : un seul essai de plus 30 min après, puis rien
  jusqu'au commit suivant (plan rc 0, essayé).
- site.yml, play « Jobs Nomad » : commit de backstage/app/, volume registre-images créé s'il manque, empreinte relue au
  registre (HEAD /v2/…/manifests, en-tête Docker-Content-Digest) et écrite dans ~/empire-ia/etat/backstage_image.txt du
  VPS. Chaque tâche a failed_when false : rien ne fait échouer le passage.
- Aucune coupure : le job backstage reste sur l'image officielle 1.55.2 ; essai local complet (Nomad 1.10.5 -dev) du job
  backstage sur l'image construite et figée par empreinte : 581 composants, faits et contrôles servis.
- renovate.json : « registry » dans les images qui gardent des données. docs/RENOVATE_COUVERTURE.md : registry, node.
- Pannes connues : docs/erreurs_connues/backstage.md (lignes 16 à 30), docs/erreurs_connues/registre_images.md (7).
  tests/test_backstage_etape2.py (10 tests, rouges sur main, verts ici).
- Reste (changements suivants) : 1) job backstage figé sur l'image construite, une fois l'empreinte relue sur la tour
  (etat/backstage_image.txt) ; 2) sonde Gatus backstage-catalogue (accès externe déclaré du catalogue, jeton hors de Git)
  avec la fiche canari incomplète ; 3) fiches 227, 392, 393 dans docs/SLO_MODULES.json ; 4) registre-images au registre
  des modules (dépendance directe de 110).
