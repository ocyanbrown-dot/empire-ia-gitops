# Erreurs connues : rôle prefect_worker (PrefectHQ/prefect, worker de type process)

Base d'erreurs connues, [R-15]. Écrite le 19/12 avant d'arrêter les anciens workers systemd au profit du job Nomad
prefect-worker ([F-24] étape 2).

- Version figée : roles/prefect_worker/defaults/main.yml (prefect_version)
- Lu le : 19/12 20:35 ET, par : session GitOps (Claude)
- Sources lues : recherche GitHub (gh api search/issues) sur PrefectHQ/prefect : « "process worker" windows » (20),
  « worker SIGTERM shutdown flow run crashed » (5), « worker duplicate run » (titres). Titres seulement : à confirmer
  par la lecture des issues avant la prochaine montée de version.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Un worker arrêté laisse ses exécutions en « Running » au lieu de « Crashed » | le serveur ne sait pas que le worker est parti | ouverte | oui : arrêt des anciens workers et drain du portable sur batterie | 3 | 3 | 3 | ancien worker arrêté seulement quand le worker Nomad de la même machine tourne ; Prefect Automations à poser pour les exécutions orphelines | tests/test_anciens_workers_arretes.py | #16746 (titre) |
| 2 | Course au SIGTERM en mode « reschedule » : exécution bloquée en AwaitingRetry | arrêt du processus pendant une reprise | ouverte | oui si une exécution est en reprise à l'arrêt d'un worker | 3 | 2 | 4 | aucun encore | à écrire | #22847 (titre) |
| 3 | Worker process qui meurt sur les crochets d'échec sous Windows | ouverte | ouverte | oui : worker du portable (Windows) | 3 | 2 | 4 | aucun encore ; Nomad relance le worker (job system) | à écrire | #17585 (titre) |
| 4 | OSError au lancement d'un job déployé sous Windows | ouverte | ouverte | oui : worker du portable | 3 | 2 | 4 | aucun encore | à écrire | #15448 (titre) |
| 5 | Double exécution d'une planification | duplication intermittente du planning | ouverte | oui : scan quotidien, canaris | 2 | 2 | 3 | concurrency_limit 1 sur le scan (PR 196) | tests/test_eau_fuites_sans_machine.py | #18894 (titre) |
| 6 | Deux workers prennent les mêmes files pendant la bascule | ancien worker systemd et worker Nomad écoutent les mêmes files | notre bascule | oui jusqu'à l'arrêt des anciens | 2 | 5 | 1 | arrêt de l'ancien dès que le worker Nomad tourne sur la machine | tests/test_anciens_workers_arretes.py | eau.txt 19/12 20:26 |
