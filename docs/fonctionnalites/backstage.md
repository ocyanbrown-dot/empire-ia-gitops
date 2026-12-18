# Carte des fonctionnalités : Backstage (avec Tech Insights et le plugin Prometheus de Roadie)

Règle [R-17] (Ocyan 18/12 21:37Z) : « Il suffit d'être assez proche des modules qu'on a déjà, puis de savoir exactement
toutes les fonctionnalités que les modules qu'on a déjà font vraiment. » Avant de chercher un nouveau module ou de
déclarer un trou, on cherche ici si un module qu'on a déjà fait le travail.

- Module : Backstage, dépôt backstage/backstage, ligne du registre 110 ; Tech Insights backstage/community-plugins,
  ligne 227 ; Tech Radar backstage/community-plugins, ligne 155 ; plugin Prometheus RoadieHQ/roadie-backstage-plugins
  (pas encore au registre)
- Version figée : aucune. Backstage n'est pas installé : aucun rôle, aucune version dans le dépôt (grep « backstage »
  sur roles/, group_vars/, host_vars/ : rien). Dernière version stable relevée : v1.56.3 (page des versions GitHub, copie
  du 03/11/2026 ; une version plus récente est possible, à relever le jour de l'installation et à figer dans le rôle).
  Paquets relevés sur npm : @backstage-community/plugin-tech-insights-node 2.3.0,
  @backstage-community/plugin-tech-insights-backend-module-jsonfc 0.6.1, @roadiehq/backstage-entity-validator v0.3.11
  (version citée par sa page) ; version de @roadiehq/backstage-plugin-prometheus à relever.
- Sources lues : npm @backstage-community/plugin-tech-insights-backend (README, config du nouveau système backend) ;
  npm @backstage-community/plugin-tech-insights-backend-module-jsonfc (README) ; npm @roadiehq/backstage-plugin-prometheus
  (README) ; npm @roadiehq/backstage-entity-validator (README) ; roadie.io/docs/tech-insights/builtin-data-sources (liste
  des faits, produit hébergé de Roadie, sert seulement à nommer les faits des 3 retrievers libres) ;
  github.com/backstage/backstage/releases. Non relus à cette passe (à relire avant installation, [R-15]) : docs
  backstage.io du catalogue, de TechDocs, du Scaffolder, de Search, des permissions et du nouveau système frontend
  (le site backstage.io n'a pas répondu).
- Lu le : 18/12/2026, par : sous-agent de la session de cartes des fonctionnalités

Avertissement honnête : Backstage est une application à générer (`npx @backstage/create-app`) en TypeScript. Le dépôt
généré (packages/app, packages/backend/src/index.ts) est le gabarit officiel, pas de la logique à nous ; ajouter un
plugin backend = une ligne `backend.add(import('<paquet>'))`, ajouter un plugin frontend = une ligne dans EntityPage.tsx
(ancien système) ou rien qu'une entrée de app-config (nouveau système frontend, à vérifier pour chaque plugin). Tout
calcul propre (un retriever de faits, un processeur du catalogue, une politique de permissions écrite en TypeScript)
serait maison.

## Fonctionnalités

| fonctionnalité | ce qu'elle fait | réglage (fichier ou clé) | état | raison si OFF ou SANS OBJET | travail maison qu'elle peut remplacer |
|---|---|---|---|---|---|
| Catalogue logiciel | liste chaque module comme entité (Component, Resource, System, API, Group) avec propriétaire et dépendances | `catalog.locations` dans app-config.yaml, fichiers catalog-info.yaml | À ACTIVER | | compte_modules.py (partie liste), docs/REGISTRE_MODULES.md généré |
| catalog-info.yaml | fiche de chaque module : metadata.title, description, tags, annotations, spec.owner, spec.dependsOn, spec.lifecycle | un fichier par module dans le dépôt | À ACTIVER | | fiches de docs/SLO_MODULES.json (raison_d_etre, mission, proprietaire, depend_de) |
| Relations dependsOn / partOf / ownedBy | graphe des dépendances entre modules | spec.dependsOn, spec.system | À ACTIVER | | colonne depend_de, chemin critique (ligne 150) |
| Catalog Graph (plugin cœur) | dessine le graphe des relations | plugin @backstage/plugin-catalog-graph | À ACTIVER | | |
| Règles du catalogue | limite les types d'entités admis par emplacement | `catalog.rules` (allow: [Component, ...]) | À ACTIVER | | |
| Validation du schéma du catalogue au chargement | refuse une entité mal formée selon le schéma officiel du type | intégré au catalogue | À ACTIVER | | aucune : ne connaît pas nos champs raison_d_etre ou mission ; un processeur de validation sur mesure = code TypeScript = maison |
| Découverte GitHub | lit les catalog-info.yaml des dépôts GitHub | module @backstage/plugin-catalog-backend-module-github, `catalog.providers.github` | À ACTIVER | | |
| Organisation GitHub | importe utilisateurs et équipes | `catalog.providers.githubOrg` | SANS OBJET | un seul compte GitHub, pas d'organisation (docs/REGLES_PRODUCTION.md, CODEOWNERS) | |
| Auth GitHub | connexion à Backstage par GitHub | `auth.providers.github` | À ACTIVER | | |
| TechDocs | publie la doc Markdown (mkdocs) de chaque module dans sa page | annotation `backstage.io/techdocs-ref`, `techdocs.builder` | À ACTIVER | | |
| Scaffolder (modèles) | formulaire qui crée une fiche ou un fichier à partir d'un modèle YAML, champs obligatoires (`required` du JSON Schema des paramètres), ouvre une PR | Template YAML, action `publish:github:pull-request` | À ACTIVER | | gabarit_brief.py en partie (une fiche ou un brief créé par formulaire avec cases obligatoires ; une fiche écrite à la main passe à côté) |
| Search | recherche dans le catalogue et TechDocs | `search` dans app-config, collateurs catalogue et techdocs | À ACTIVER | | |
| Permissions | qui peut voir ou modifier quoi | `permission.enabled` + politique | À ACTIVER | | une politique sur mesure s'écrit en TypeScript (maison) ; politique par config seulement avec un plugin RBAC de la communauté, à vérifier |
| Notifications et Signals (cœur) | messages dans Backstage et mises à jour en direct | plugins notifications et signals | À ACTIVER | | |
| Page d'accueil (home) | page d'accueil, peut afficher la charte | plugin home | À ACTIVER | | « page d'accueil de Backstage » de docs/CHARTE_STATUTS.md |
| API docs | affiche OpenAPI, AsyncAPI, GraphQL, gRPC | entités kind: API | À ACTIVER | | |
| Kubernetes | état des pods par entité | plugin kubernetes | SANS OBJET | aucun Kubernetes chez nous : la répartition est Nomad ([R-10]) | |
| Plugin Nomad (communauté) | allocations et jobs Nomad par entité | @backstage-community/plugin-nomad, annotations nomad.io/* | à vérifier | existence et annotations à relire avant de le poser | eau_mesure.py en partie (vue seulement, pas la mesure) |
| GitHub Actions (communauté) | exécutions des workflows par entité | @backstage-community/plugin-github-actions, annotation github.com/project-slug | À ACTIVER | | |
| GitHub Issues (communauté) | issues du dépôt dans la page de l'entité | @backstage-community/plugin-github-issues | À ACTIVER | | questions_ocyan.py en partie (afficher les issues `question-ocyan` ; le filtre par étiquette est à vérifier) |
| Lighthouse (communauté) | audits de performance de sites web | plugin lighthouse | SANS OBJET | aucun site web à auditer dans le périmètre actuel | |
| Tech Radar (communauté) | adopter, essayer, évaluer, retirer pour chaque module | plugin tech-radar, données en JSON | À ACTIVER | | colonne « retirer / remplacer » du registre |
| Tech Insights, backend | enregistre des faits par entité et les garde dans la base de Backstage | `techInsights.factRetrievers.<id>.cadence` et `.lifecycle` (maxItems ou timeToLive) dans app-config.yaml | À ACTIVER | | |
| Retriever entityMetadataFactRetriever | faits de complétude de la fiche : titre, description, tags présents (noms exacts à relire dans le code de la version figée : hasTitle, hasDescription, hasTags) | `techInsights.factRetrievers.entityMetadataFactRetriever` | À ACTIVER | | compte_modules.py en partie (fiche incomplète) si mission = metadata.description |
| Retriever entityOwnershipFactRetriever | faits sur spec.owner : propriétaire présent, propriétaire de type Group (hasOwner, hasGroupOwner) | `techInsights.factRetrievers.entityOwnershipFactRetriever` | À ACTIVER | | contrôle du champ proprietaire |
| Retriever techdocsFactRetriever | fait : annotation backstage.io/techdocs-ref présente | `techInsights.factRetrievers.techdocsFactRetriever` | À ACTIVER | | |
| Retriever sur mesure | n'importe quel fait (lecture de Prometheus, de spec.raison_d_etre…) | interface FactRetriever en TypeScript | OFF | ce serait du code à nous (maison), contraire à [F-05] | |
| Module jsonfc (vérificateur de faits) | règles json-rules-engine écrites en YAML : un check = factIds + conditions (operator equal…) | `techInsights.factChecker.checks.<nom>` dans app-config.yaml | À ACTIVER | | compte_modules.py en partie (complétude : titre, description, propriétaire) |
| Scorecards Tech Insights (frontend) | affiche les checks réussis ou ratés par entité | plugin tech-insights frontend | À ACTIVER | | |
| Plugin Prometheus de Roadie, annotation prometheus.io/rule | un graphe (ligne ou aire) par requête PromQL ou règle d'enregistrement, regroupé par étiquette (`regle|etiquette`) | annotation `prometheus.io/rule` | À ACTIVER | | compte_modules.py (affichage du niveau) si le niveau est une règle d'enregistrement Prometheus |
| Plugin Prometheus de Roadie, annotation prometheus.io/alert | tableau des alertes (état, valeur, étiquettes) ; `all` = toutes | annotation `prometheus.io/alert`, filtre `prometheus.io/labels` | À ACTIVER | | le OUI/NON live de la charte : une alerte de brûlure Sloth active sur le module = NON |
| Plugin Prometheus, plusieurs instances | choisit l'instance Prometheus par entité | `prometheus.instances`, annotation `prometheus.io/service-name`, `proxy` | À ACTIVER | | |
| Roadie backstage-entity-validator (CLI et action GitHub) | valide chaque catalog-info.yaml en CI, avec un schéma JSON sur mesure | action `RoadieHQ/backstage-entity-validator`, entrée `validationSchemaFileLocation` (CLI `-l`) | À ACTIVER | | partie « fiche incomplète » de compte_modules.py et de Conftest : refuse la PR si raison_d_etre, mission ou propriétaire manque |

## Travaux maison que ce module peut reprendre

| pièce maison | fonctionnalité qui la remplace | preuve à obtenir |
|---|---|---|
| roles/ansible_pull/files/compte_modules.py (niveaux de la charte) | En partie. Le calcul du niveau ne peut pas se faire dans Backstage sans retriever sur mesure (maison). Par config : le niveau est calculé en règle d'enregistrement Prometheus à partir des alertes Sloth et des sondes, et Backstage l'affiche par `prometheus.io/rule` (graphe) et `prometheus.io/alert` + `prometheus.io/labels` (tableau OUI/NON). La complétude de la fiche passe par jsonfc sur les 3 retrievers intégrés, plus entity-validator en CI pour nos champs propres. | pour un module, page Backstage qui montre la règle de niveau et l'alerte de brûlure ; un catalog-info sans mission refusé en CI (test rouge puis vert) |
| roles/ansible_pull/files/suivi_pieces.py (suivi des pièces maison) | En partie : chaque pièce maison devient une entité du catalogue avec `spec.lifecycle: deprecated` et une relation vers son remplaçant ; Tech Radar montre « retirer ». Le verdict REMPLACÉE (remplaçant EN SERVICE) reste un calcul : par la même règle Prometheus que le niveau, pas par Backstage. | page des entités deprecated avec le niveau du remplaçant affiché |
| ~/empire-ia/scripts/gabarit_brief.py | En partie : modèle du Scaffolder avec paramètres `required`. Le plan désigne GitHub Issue Forms ; une issue créée par l'API passe à côté des deux. | brief créé par le formulaire, refusé si une case manque |
| roles/coordination_github/files/questions_ocyan.py | En partie : plugin GitHub Issues affiche les issues ; le compte des `question-ocyan` vers un fichier d'état n'est pas couvert. | à vérifier (filtre par étiquette du plugin) |
| registre généré (ligne 48 maison) | Catalogue Backstage | toutes les lignes du registre présentes en entités |

## Ce que ce module ne fait pas

- Il ne calcule pas un niveau à partir de Prometheus par config : les 3 retrievers intégrés ne lisent que la fiche (titre,
  description, tags, propriétaire, techdocs-ref). Lire Prometheus demande un FactRetriever écrit en TypeScript (README de
  plugin-tech-insights-backend : « handler » qui fait la logique). Le calcul va donc dans Prometheus (règles
  d'enregistrement) et Sloth, que nous avons déjà.
- Les retrievers intégrés ne lisent pas un champ arbitraire comme spec.raison_d_etre ou une annotation à nous (la page
  du backend ne le décrit pas). Pour vérifier ces champs sans code : action entity-validator en CI avec un schéma JSON
  (`required`), ou Conftest que nous avons déjà ; ou porter la mission dans metadata.description (vérifiée par
  entityMetadataFactRetriever).
- La validation intégrée du catalogue ne connaît que le schéma officiel de chaque type ; refuser une fiche incomplète au
  chargement demande un processeur sur mesure (code). Le refus se fait donc en CI, avant la fusion.
- Le plugin Prometheus de Roadie ne documente que des graphes et un tableau d'alertes : pas d'affichage d'une valeur
  unique (à vérifier sur la version figée).
- Kubernetes ne s'applique pas : nos charges sont placées par Nomad.
