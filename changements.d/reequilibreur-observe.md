## 30/12 : Rééquilibreur — rendre à spread le pouvoir de re-placer les jobs en cours (FOCUS point 3, mode observation)

Point 3 (l'eau, répartition de charge). Le cluster est en `spread` (imposé par `[R-18]`, auto-corrigé par le
réconciliateur — binpack ne peut pas tenir). Mais spread ne vote **qu'au placement** : Nomad ne redéplace jamais un
alloc déjà en cours (manque reconnu, aucun rééquilibreur natif ; l'Enterprise DAS ne fait que du right-size). D'où la
tour à 92 % réservé pendant qu'un portable est à 0 % : des jobs posés quand la tour avait de la place y sont restés.

Le seul geste **officiel** pour re-placer un alloc en cours est `nomad alloc stop <id>` → nouvelle évaluation →
spread le repose sur le nœud le plus libre. Ce module automatise ce geste, prudemment.

- **Moteur** : `roles/verite/files/reequilibreur.py` (bibliothèque standard). À chaque passage : ne fait rien si
  l'algorithme vivant n'est pas `spread` ; lit la réservation CPU par nœud éligible ; si l'écart (plus chargé − moins
  chargé) dépasse le seuil (25 pts), choisit **un** alloc déplaçable sur le nœud le plus chargé qui **rentre** sur le
  plus libre sous une marge (10 %) et réduit vraiment l'écart ; `nomad alloc stop` → spread le repose ailleurs.
- **Garde-fous durs (testés)** : ne déplace **jamais** un job TABOU (claude-rc, agentgateway/GLM, traefik, Hermes,
  porte-litellm), ni un non-service (system/batch/sysbatch), ni un job épinglé dur (`node.unique.name` → reviendrait au
  même nœud), ni un job montant un **volume** (données locales), ni un alloc non sain ; **un seul** déplacement par
  passage ; refroidissement 1 h par job. Entièrement **réversible** : ne modifie aucune spec, ne fait que déclencher le
  reschedule que spread était censé faire. Logique pure testée hors ligne : `tests/test_reequilibreur.py` (16 cas,
  prouve surtout les REFUS).
- **Déploiement en OBSERVE d'abord** : `nomad/jobs/reequilibreur.nomad.hcl`, périodique (15 min, tour, raw_exec).
  `REEQ_ACTIF=non` par défaut → il ne fait que **nommer** dans ses logs l'alloc qu'il déplacerait, **sans rien bouger**.
  On le regarde choisir le bon candidat avant de passer `REEQ_ACTIF=oui`. Script posé dans la variable Nomad
  `nomad/jobs/reequilibreur` par `taches/reequilibreur_jeton.yml` (importée par le play « Jobs Nomad »).

Refs #972
