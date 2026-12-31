## 30/12 : Rééquilibreur — rendre à spread le pouvoir de re-placer les jobs en cours (FOCUS point 3, mode observation)

Point 3 (l'eau, répartition de charge). Le cluster est en `spread` (imposé par `[R-18]`, auto-corrigé par le
réconciliateur — binpack ne peut pas tenir). Mais spread ne vote **qu'au placement** : Nomad ne redéplace jamais un
alloc déjà en cours (manque reconnu, aucun rééquilibreur natif ; l'Enterprise DAS ne fait que du right-size). D'où la
tour à 92 % réservé pendant qu'un portable est à 0 % : des jobs posés quand la tour avait de la place y sont restés.

Le seul geste **officiel** pour re-placer un alloc en cours est `nomad alloc stop <id>` → nouvelle évaluation →
spread le repose sur le nœud le plus libre. Ce module automatise ce geste, prudemment.

**Pourquoi maison (zéro maison, [F-05]) — inscrit dans `ci/regles/pieces_depot.txt`** : recherche faite avant de
construire. Aucun outil officiel/OSS ne rééquilibre les allocs en cours par charge de nœud : HashiCorp traîne la
demande depuis ~8 ans (issues #1635, #10039, **ouvertes, hors roadmap**) ; le Nomad Autoscaler change le `count` ou
ajoute/retire des nœuds (pas le placement) ; l'Enterprise DAS ne fait que du right-size de réservations. Le seul outil
dédié, `pbd916/nomad-descheduler` (MIT, 1 étoile, non éprouvé), a le bon **modèle de sûreté** mais ne dés-empile que
plusieurs copies du **même** groupe sur un nœud — or nos jobs sont **distincts, count=1** (vérifié : zéro empilement
même-groupe live), il ne bougerait rien ici. On emprunte donc ses garde-fous et on cible la **réservation par nœud**,
ce qu'aucun n'offre. **Remplacement** : dès que Nomad livrera un rééquilibrage natif (ou que nomad-descheduler mûrira
vers un ciblage par charge), ce module sera retiré à son profit.

- **Moteur** : `roles/verite/files/reequilibreur.py` (bibliothèque standard). À chaque passage : ne fait rien si
  l'algorithme vivant n'est pas `spread` ; lit la réservation CPU par nœud éligible ; si l'écart (plus chargé − moins
  chargé) dépasse le seuil (25 pts), choisit **un** alloc déplaçable sur le nœud le plus chargé qui **rentre** sur le
  plus libre sous une marge (10 %) et réduit vraiment l'écart ; `nomad alloc stop` → spread le repose ailleurs.
- **Garde-fous durs (testés, modèle inspiré de nomad-descheduler)** : ne déplace **jamais** un job TABOU (claude-rc,
  agentgateway/GLM, traefik, Hermes, porte-litellm), ni un non-service (system/batch/sysbatch), ni un job épinglé dur
  (`node.unique.name` → reviendrait au même nœud), ni un job montant un **volume** (host/CSI, données locales), ni un
  job à **disque éphémère collant** (`sticky`), ni un job **en déploiement** ou aux **comptes incohérents** (groupe en
  mouvement), ni un alloc non sain ou **trop jeune** (< 15 min, laisser spread se stabiliser) ; **un seul** déplacement
  par passage ; refroidissement 1 h par job. Entièrement **réversible** : ne modifie aucune spec, ne fait que déclencher
  le reschedule que spread était censé faire. Logique pure testée hors ligne : `tests/test_reequilibreur.py` (23 cas,
  prouve surtout les REFUS).
- **Déploiement en OBSERVE d'abord** : `nomad/jobs/reequilibreur.nomad.hcl`, périodique (15 min, tour, raw_exec).
  `REEQ_ACTIF=non` par défaut → il ne fait que **nommer** dans ses logs l'alloc qu'il déplacerait, **sans rien bouger**.
  On le regarde choisir le bon candidat avant de passer `REEQ_ACTIF=oui`. Script posé dans la variable Nomad
  `nomad/jobs/reequilibreur` par `taches/reequilibreur_jeton.yml` (importée par le play « Jobs Nomad »).

Refs #972
