## Tech Radar de Backstage (module 155) mis en service (FOCUS point 6)

Le plugin Tech Radar de Backstage montre chaque module décidé du registre sur le radar, son anneau = son verdict
vivant lu dans Prometheus (empire:module:niveau), jamais écrit à la main : Adopter (niveau 4,5 ou 5), Essayer (4),
Évaluer (2 ou 3), Retirer (sous 2). Quadrants = bandes de numéro du registre (partition factuelle). Dépend de
Backstage (110) et d'ansible-core (100), tous deux déjà en service.

- backstage/app : ajout de `@backstage-community/plugin-tech-radar` 2.1.0 et `-common` 1.25.0 (paquets officiels de
  backstage/community-plugins, alignés sur Backstage 1.58 ; zéro pièce maison). `@backstage/plugin-tech-radar` est
  déprécié et déplacé vers la version communautaire : ne pas l'utiliser. Branchés par le nouveau système frontal
  (import par défaut de `/alpha`, page `/tech-radar`), feuille de style `@backstage/ui` importée. Le chargeur par
  défaut est remplacé par `EmpireTechRadarApi` (`modules/techRadar`, un `createFrontendModule` qui vise `pluginId:
  'tech-radar'` avec un `ApiBlueprint` sans nom) : il lit `empire:module:niveau` par le proxy Prometheus déjà déclaré
  pour le plugin Prometheus de Roadie (393). `yarn.lock` régénéré (yarn 4.13.0, nodeLinker node-modules).
- Image reconstruite par le job `backstage-image` (yarn install --immutable, tsc, build:backend, buildx --push au
  registre local de la tour 127.0.0.1:5000) ; le job `backstage` passe à l'image figée `commit@sha256`.
- Preuve : sonde Gatus `tech-radar` (`roles/gatus_preuves/templates/56-modules.yaml.j2`) interroge la source du radar
  (Prometheus de la tour, `clamp_max(count(empire:module:niveau) or vector(0), 1)`) de l'extérieur ; objectif Sloth
  `tech-radar-fraicheur` (`slo/tech-radar.yaml`, ajouté à `verite_slo`) sur la fraîcheur de cette source (fenêtre
  courte sans alerte page = 4.5t ; module cadencé, canari sans objet). Fiche 155 : `sli_requete` réelle (plus de
  « sonde à poser »), `preuve.travail` câblée en `{"sloth":[["tech-radar","tech-radar-fraicheur"]]}`.
- Pannes connues : `docs/erreurs_connues/tech-radar.md`.
