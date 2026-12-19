### Intégration : reprise des exécutions Prefect coupées par Nomad, alerte « worker hors Nomad »

- Coordination 19/12 01:49Z : une exécution coupée (worker arrêté, allocation déplacée, portable sur batterie) reprend
  après sa dernière tâche finie, sur n'importe quel worker. Fonctions officielles de Prefect 3.9.8 seulement : battement
  de cœur des flux (60 s, job prefect-worker), automatisations « reprise-sans-battement-vers-crashed » (recette
  officielle « detect zombie flows », 5 min) et « reprise-crashed-vers-scheduled » (2 reprises au plus, seulement ce
  Crashed-là), pour les déploiements étiquetés « reprise » (canari, fuites-depot ; chaîne du Reel non touchée, F-11).
- fuites-depot en deux tâches : scan persisté (cache INPUTS + TASK_SOURCE + RUN_ID, nouveaux essais), puis jugement.
  Stockage des résultats lisible par la tour, le VPS et le portable : bloc officiel RemoteFileSystem de Prefect en sftp
  vers la tour (paramiko ajouté à Prefect par uv), clé créée sur la tour, rangée dans la variable Nomad
  nomad/jobs/prefect-worker et donnée au worker par son environnement (gabarit non bloquant, essayé sur un agent Nomad
  1.10.5 local : clé rendue octet pour octet).
- Cloisonnement (19/12, oui écrit d'Ocyan pour sudo une fois) : la clé n'est plus autorisée pour godadmin (sftp-server -d
  n'enfermait pas : elle ouvrait tous ses fichiers ; ligne retirée de ~godadmin/.ssh/authorized_keys si un essai l'avait
  posée). Elle n'ouvre que le compte système prefect-resultats (sans shell, mot de passe « * »), enfermé par sshd :
  /etc/ssh/sshd_config.d/10-prefect-resultats.conf (Match User, ChrootDirectory /srv/prefect-resultats à root 0755,
  ForceCommand internal-sftp, ni tunnel, ni terminal, ni transfert, clé lue dans /etc/ssh/cles_autorisees/%u à root).
  Seul dossier inscriptible : /srv/prefect-resultats/resultats, vu « /resultats » par les workers. Posé par le passage
  root de la tour (roles/prefect_worker/tasks/resultats_racine.yml, importé avec l'étiquette root) : sshd -t avant et
  après, retour arrière si refusé, try-reload-or-restart, réglages effectifs relus par sshd -T. D'ici là, les flux
  gardent leurs résultats sur la machine. ~/empire-ia/prefect-resultats n'est ni lu ni effacé. Essai local (OpenSSH
  9.6p1, Ubuntu 24.04) : racine vue = /resultats, /home et /etc/passwd absents, commande et tunnel refusés, racine en
  0775 refusée par sshd. Pannes connues : docs/erreurs_connues/prefect_worker.md lignes 16 à 22.
- Worker du portable arrêté par SIGINT (nomad #13430). Alertes Prometheus : PrefectWorkerHorsNomad (worker en ligne du
  pool eau dont le nom ne finit pas par « -nomad », lu à l'API de Prefect par blackbox, l'exporteur officiel n'ayant
  aucune mesure des workers), PrefectWorkersIllisibles, PortableDeuxWorkersPrefect (nomad #28775, collecteur process de
  windows_exporter) ; essais promtool dans outils/tests_prometheus/workers_prefect.yml.
- Essai local de bout en bout (serveur Prefect 3.9.8, worker coupé par SIGINT, second worker « autre machine ») :
  Crashed à 5 min, replanifiée, première tâche relue en Cached, flux Completed. Cinq défauts trouvés et réglés avant
  la PR (boucle de replanification, stockage non enregistré refusé, mise à jour d'automatisation qui oublie ses seaux,
  clé illisible par le worker, gabarit en échec) : docs/erreurs_connues/prefect_worker.md lignes 8 à 15.
