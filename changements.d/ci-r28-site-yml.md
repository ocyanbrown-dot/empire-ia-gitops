## 23/12 : CI [R-28] — le garde « fichiers lus » ne pèse plus site.yml, qui laissait main rouge (issue #674, FOCUS point 6)

- Symptôme : la barrière « 1. ansible-lint et syntaxe » finissait **rouge sur main** après une PR « chapitre » qui touche
  `site.yml` (incident 23/12, merge #752), alors qu'ansible-lint **passait** (0 défaut). La sonde `ansible-lint-barriere`
  tombait donc à 0 et le module #345 restait bloqué sous 4.0, sans aucune faute réelle.
- Cause : sur un push vers main il n'y a pas d'étiquette `chapitre`, donc le lint tourne en mode cibles. Le garde-fou
  [R-28] comparait les « files processed » d'ansible-lint à `find cibles + 5`. Quand `site.yml` est une cible, il est lu
  avec `--exclude roles --exclude taches` (il ne LINTE aucun rôle) mais ansible-lint **traite quand même le graphe
  entier** (group_vars, host_vars, rôles référencés) : 239 fichiers « processed » pour 795 « encountered », contre 18
  attendus → faux positif. L'étiquette `chapitre` (lint complet, pas de garde) masquait le problème côté PR, mais le
  push vers main re-déclenche le même calcul sans étiquette.
- Correctif : le garde [R-28] ne pèse plus QUE l'appel sur les rôles/taches (`/tmp/lint_autres.log`), là où une lecture
  complète cachée serait un vrai risque. L'appel sur `site.yml` est exempté : `--exclude roles --exclude taches` lui
  interdit déjà de linter un rôle, donc son traitement du graphe entier est légitime, pas une lecture cachée. La
  protection reste entière pour une cible rôle/taches qui déborderait.
- Réversible (une ligne de logique dans `.github/workflows/barrieres.yml`). Ne touche ni les rôles, ni les machines, ni
  Hermes/traefik. Débloque la remise à la vérité de la barrière main et, par ricochet, le module #345.
- Refs #674.
