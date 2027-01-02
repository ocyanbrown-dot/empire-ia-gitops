# Erreurs connues : restic_sauvegarde (restic/restic, sauvegarde chiffrée de la tour vers le VPS)

Base d'erreurs connues (Known Error Database, ITIL 4) selon docs/RAPPELS.md [R-15] et docs/PLAN_MISE_EN_SERVICE.md
section 5.1. Une ligne par panne qui peut nous toucher. Le rôle existait déjà (il remplace la pièce maison
backup-mirror.sh, retirée le 17/12) ; cette base est remplie à l'occasion de l'ajout de la sentinelle du battement,
en relisant le code du rôle et les deux incidents réels de sa mise en place.

- Version figée : restic 0.20.0 (binaire posé par le rôle outils_utilisateur, somme SHA-256 vérifiée)
- Lu le : 29/12 17:45 ET, par : session claude-rc (restic-sentinelle)
- Sources lues :
  - code du rôle : defaults/main.yml, tasks/main.yml, templates (sauvegarde + sentinelle)
  - relevé en direct : Prometheus de la tour (série gatus_results_endpoint_success{name="sauvegarde-restic"} :
    47 échantillons sur 24 h, présente ~10 min/jour), 29/12
  - incidents : disque du VPS rempli par un venv le 13/12 (ancienne copie cassée) ; « du » surestimant la taille le 17/12
  - doc restic : backend sftp, --retry-lock, forget --prune --keep-*, check --read-data-subset, snapshots --json

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | le module 268 oscille : il n'est EN SERVICE que ~10 min/jour puis retombe | le battement n'est poussé qu'une fois par jour (après la sauvegarde), or Gatus oublie la métrique en mémoire à chaque rechargement de conf.d ; entre deux, la série disparaît et la fiche 268 devient illisible | toutes avant la sentinelle | oui : vu en direct le 29/12 (47 échantillons/24 h) | 3 | 5 | 4 | sentinelle (restic-sentinelle.timer, 5 min) qui pousse l'état réel lu dans systemd local, pour que la série reste continûment présente | tests/test_restic_sentinelle.py | relevé Prometheus 29/12 |
| 2 | la sauvegarde remplit le disque du VPS et casse la copie | un environnement regénérable (venv, node_modules) est sauvegardé et gonfle le dépôt | backup-mirror et restic sans exclusions | oui sans exclusions (vu le 13/12 : graphrag/venv) | 4 | 3 | 2 | restic_exclusions = venv, .venv, __pycache__, node_modules, *.pyc (vider la liste pour tout reprendre) | aucun | incident 13/12 (logs backup-mirror du VPS) |
| 3 | Gatus passe au rouge « place insuffisante » alors qu'il reste de la place | « du » comptait la taille brute (doublons et données compressibles) ; le vrai dépôt, après déduplication et compression, est bien plus petit | mesure par « du » (backup-mirror) | non depuis le correctif, oui avant | 3 | 3 | 3 | place mesurée par restic lui-même (backup --dry-run, data_added_packed) + marge restic_marge_go = 15 Go avant de créer le dépôt | aucun | incident 17/12 |
| 4 | la clé de la tour ouvre un shell ou un tunnel sur le VPS | clé SSH sans restriction dans authorized_keys | toute clé non restreinte | non : commande forcée | 4 | 2 | 1 | authorized_keys : restrict,command="/usr/lib/openssh/sftp-server" (aucun shell, aucun tunnel) | aucun | revue du rôle |
| 5 | tour reconstruite = sauvegarde illisible à jamais | le mot de passe du dépôt, généré sur la tour, n'existe que sur la tour | toutes | non : copie gardée sur le VPS | 5 | 2 | 2 | copie 0600 du mot de passe sur le VPS, jamais écrasée (force: false) ; relue si la tour est neuve | aucun | revue du rôle |
| 6 | backup ou forget bloqués : « repository is already locked » | un verrou restic reste après un arrêt brutal de la sauvegarde précédente | toutes | oui si une passe est tuée | 2 | 2 | 2 | --retry-lock 2h sur backup, forget et check | aucun | doc restic (verrous) |
| 7 | faux vert : restic backup sort 0 sans instantané neuf de la tour | le code de sortie seul ne prouve pas qu'un instantané daté a été écrit | toutes | oui si on ne lisait que le code | 3 | 2 | 3 | le script relit snapshots --latest 1 et exige un instantané daté d'après le début (sinon echec « aucun-instantane-neuf ») ; la sentinelle n'est verte que si la dernière exécution a réussi | tests/test_restic_sentinelle.py (échec → faux) | revue du rôle |
| 8 | la minuterie part alors que le dépôt n'existe pas encore | sauvegarde lancée sans dépôt créé | toutes | non : la minuterie n'est activée que quand le dépôt existe (ou vient d'être créé) | 2 | 2 | 2 | condition restic_depot_vu.rc == 0 ou init changé avant d'activer restic-sauvegarde.timer ; la sentinelle, elle, tourne toujours et dira false tant qu'aucune sauvegarde n'a réussi | aucun | revue du rôle |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 29/12 | module 268 oscillant (EN SERVICE ~10 min/jour) | battement poussé une seule fois par jour ; Gatus oublie la métrique au rechargement de conf.d | sentinelle restic-sentinelle.sh/.service/.timer (5 min), tests/test_restic_sentinelle.py |
| 01/01 | la copie « sur portable1 » est préparée sur la tour : dossier, mot de passe et clé posés sur la tour, clé d'hôte de la tour enregistrée pour 100.64.0.4, puis restic refusé par SSH ; passage vert | ansible-pull ajoute « -c local » ; les portables n'avaient pas ansible_connection, la délégation restait locale | ansible_connection: ssh écrit, nom de la machine vérifié avant toute écriture, tests/test_delegation_connexion_explicite.py |
| 01/01 | sauvegardes invisibles côté Prometheus : `{__name__=~".*restic.*"}` VIDE (Ocyan « rien d'invisible »), la fraîcheur ne passait que par le battement Gatus | aucune métrique restic exposée ; node_exporter a un collecteur textfile mais aucun fichier restic | la sentinelle écrit EN PLACE empire_restic.prom (restic_derniere_sauvegarde_timestamp + restic_instantanes_total, depot=vps\|portable), fichier pré-créé godadmin par node_exporter ; les scripts de sauvegarde déposent le nombre d'instantanés (.nb) ; tests/test_restic_textfile.py (rouge sur main) ; prouvé en direct (Prometheus tour : vps=9, portable=1) |
| 02/01 | forget --prune bloque 2 h puis forget-code-11 : cycle en echec, restic-vps.etat=0, battement sauvegarde-restic rouge, 268 coince a 1 | verrou restic perime (proprietaire PID mort, pose a 01:47 par une passe tuee) non retire par --retry-lock 2h (panne connue #6, reglage insuffisant) | restic unlock (perimes seulement) avant le backup dans restic-sauvegarde.sh et restic-copie-portable.sh |
