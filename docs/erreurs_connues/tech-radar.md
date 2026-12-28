# Erreurs connues : plugin Tech Radar de Backstage (@backstage-community/plugin-tech-radar)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT l'installation, selon docs/RAPPELS.md [R-15] et
docs/PLAN_MISE_EN_SERVICE.md section 5.1. Une ligne par panne qui peut nous toucher. Le Tech Radar est un plugin
frontal de l'application backstage/app (module 110), construite par le job batch backstage-image et servie par le job
backstage sur la tour. Le radar lit la seule source de vérité — Prometheus, empire:module:niveau — par le proxy du
backend Backstage ; aucune donnée n'est écrite à la main.

- Version figée : @backstage-community/plugin-tech-radar 2.1.0 et @backstage-community/plugin-tech-radar-common 1.25.0
  (backstage/app/packages/app/package.json ; annotations Renovate du dépôt, famille @backstage-community/* déjà suivie
  par le plugin tech-insights). Alignés sur Backstage 1.58.0.
- Lu le : 28/12/2026, par : session GitOps (Claude), sous-tâche Tech Radar (155).
- Sources lues :
  - npm : registry.npmjs.org — @backstage/plugin-tech-radar/latest (DÉPRÉCIÉ, champ "moved" vers la version
    communautaire, dernière 0.7.4 épinglée sur core-components ^0.14.4 : incompatible avec 1.58) ;
    @backstage-community/plugin-tech-radar/latest (2.1.0, deps core-components ^0.18.17, frontend-plugin-api ^1.1.0,
    core-compat-api ^0.6.1 : correspondance exacte avec le socle 1.58.0) ; versions.backstage.io manifest 1.58.0.
  - code (github.com/backstage/community-plugins, workspaces/tech-radar) : src/alpha.tsx (createFrontendPlugin,
    PageBlueprint path '/tech-radar', ApiBlueprint sans nom = id d'extension api:tech-radar), src/api.ts
    (techRadarApiRef, TechRadarApi.load(id: string | undefined)), tech-radar-common/src/model.ts
    (TechRadarLoaderResponse : quadrants/rings/entries ; RadarEntrySnapshot.date est un vrai objet Date) ; doc
    officielle backstage.io « nouveau système frontal » et « Extension overrides ».

## Pannes

1. Mauvais paquet. `@backstage/plugin-tech-radar` est déprécié et déplacé ; sa dernière version (0.7.4) ne se compile
   pas contre Backstage 1.58 (core-components ^0.14.4). Réglage : utiliser `@backstage-community/plugin-tech-radar`
   (+ `-common`) uniquement. Déjà fait.
2. Radar non stylé en 2.x : le composant exige la feuille `@backstage/ui`. Réglage : `import '@backstage/ui/css/styles.css'`
   une fois dans App.tsx. Déjà fait.
3. `date` de la ligne de temps : TechRadarLoaderResponse attend un vrai objet Date, pas une chaîne. Le chargeur
   EmpireTechRadarApi construit `new Date(...)` (ici l'horodatage du passage). Sinon le composant casse à l'affichage.
4. Accès à la source. Le proxy Prometheus de Backstage exige le jeton de l'utilisateur connecté : le radar fonctionne
   pour une session connectée. La sonde Gatus `tech-radar`, elle, lit Prometheus directement sur le maillage (sans
   jeton) : elle vérifie la source du radar, pas le rendu. Le rendu se vérifie une fois, connecté.
5. Chargeur par défaut vs chargeur maison : remplacer l'API par défaut passe par un `createFrontendModule` visant
   `pluginId: 'tech-radar'` avec un `ApiBlueprint` SANS nom (même id `api:tech-radar`), placé APRÈS le plugin dans
   `features`. Un nom explicite créerait une seconde extension au lieu de remplacer la première.
6. Image immuable : une donnée de radar figée dans l'image serait toujours périmée. Le radar lit donc Prometheus en
   direct ; rien à régénérer, fraîcheur garantie par la péremption Prometheus (5 min).
