### Intégration : Backstage étape 2, image construite avec Tech Insights (227) et le plugin Prometheus de Roadie (393), FOCUS point 3 ([F-19])

- Ocyan 18/12 18:13Z « Donc, j'ai dit oui à tout. » ; 19/12 02:32Z « c'est mieux d'être lancé avec Nomad. On veut pas
  loader encore une fois le VPS ». L'image officielle ghcr.io/backstage/backstage n'accepte aucun plugin et n'est plus
  publiée depuis 1.55.2 (backstage #37229).
- backstage/app : sortie de « npx @backstage/create-app@0.9.5 » (Backstage 1.58.0, nouveau système frontal), plus les
  plugins branchés : @backstage-community/plugin-tech-insights (+ backend, + jsonfc) et
  @roadiehq/backstage-plugin-prometheus (adaptateurs officiels convertLegacy*). Aucun code à nous : paquets officiels et
  configuration seulement (zéro pièce maison, Ocyan 17/12 14:01).
- Tech Insights : les 3 récupérateurs intégrés allumés et 6 contrôles json-rules-engine en configuration, un par fait
  (titre, description, étiquettes, propriétaire, propriétaire de groupe, TechDocs) ; actions MCP de Tech Insights
  allumées. La fiche de la charte et la porte « EN SERVICE permis » n'y sont pas : le module maison
  (plugins/tech-insights-backend-module-fiche-empire) qui lisait les annotations empire-ia/* est retiré de la branche le
  19/12, aucun récupérateur officiel ne rend la valeur d'une annotation (code publié de tech-insights-backend 3.4.0 et
  jsonfc 0.12.1 lu). TROU écrit dans docs/PIECES_MAISON.md (motif *fiche-empire*) avec les candidats vérifiés ; candidat
  officiel pour le lot suivant : @red-hat-developer-hub/backstage-plugin-scorecard-backend-module-catalog 0.4.0. La règle
  de la fiche complète reste gardée par policy/registre/fiche.rego (Conftest) et compte_modules.py.
- Plugin Prometheus : proxy /prometheus/api vers http://100.64.0.2:9095/api/v1/ (GET seulement). Le catalogue (job
  backstage) porte sur chaque module qui a sa sonde slo-<service> la même série OUI/NON que la sonde Gatus
  (prometheus.io/rule, min(…) au pire objectif comme la sonde depuis main), et ses alertes SloBudget*
  (prometheus.io/alert, labels) : 22 modules aujourd'hui.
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
  backstage sur l'image construite et figée par empreinte : 581 composants servis. Après le retrait du module maison :
  yarn install --immutable (yarn.lock inchangé par yarn), yarn tsc, backstage-cli config:check et le schéma de jsonfc sur
  les 6 contrôles passent (essai local, 19/12).
- renovate.json : « registry » dans les images qui gardent des données. docs/RENOVATE_COUVERTURE.md : registry, node.
- Pannes connues : docs/erreurs_connues/backstage.md (lignes 16 à 30), docs/erreurs_connues/registre_images.md (7).
  tests/test_backstage_etape2.py (10 tests, rouges sur main, verts ici).
- Reste (changements suivants) : 0) TROU de la fiche : brancher le plugin Scorecard de redhat-developer/rhdh-plugins et son
  module catalog (13 champs en configuration ; canari conditionnel et porte des 13 champs non couverts) ; 1) job backstage figé sur l'image construite, une fois l'empreinte relue sur la tour
  (etat/backstage_image.txt) ; 2) sonde Gatus backstage-catalogue (accès externe déclaré du catalogue, jeton hors de Git)
  avec la fiche canari incomplète ; 3) fiches 227, 392, 393 dans docs/SLO_MODULES.json ; 4) registre-images au registre
  des modules (dépendance directe de 110).
