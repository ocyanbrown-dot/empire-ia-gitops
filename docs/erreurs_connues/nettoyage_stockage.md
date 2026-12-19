# Erreurs connues : rôle nettoyage_stockage (systemd/systemd journald, apt, moby/moby builder.gc et log-opts, microsoft/WSL sparse VHD)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT le premier passage, selon docs/RAPPELS.md [R-15].
Rôle posé pour la demande d'Ocyan du 19/12 16:01Z (« Faire un gros clean up de tout les stockage de tout les appareils
ça serait bien » ; « En autant que docker ne prennent pas toute la place de mon stockage de portable »). Le rôle ne
retire rien lui-même : réglages officiels des caches purs, puis inventaire en lecture seule.

- Version figée : aucune (systemd, apt et Docker Engine déjà installés par Ubuntu et par Docker sur le VPS, la tour et
  l'Ubuntu de WSL2 du portable ; versions lues par le rôle) ; réglages visés : `SystemMaxUse` (journald.conf.d),
  `APT::Periodic::AutocleanInterval` (apt.conf.d), `builder.gc` et `log-opts` (/etc/docker/daemon.json, fusion)
- Lu le : 19/12 11:20 ET (16:20Z), par : session nettoyage-stockage (issue #21)
- Sources lues :
  - issues : `gh api -X GET search/issues` sur moby/moby (« builder gc defaultKeepStorage », « builder gc policy
    daemon.json », « log-opts max-size daemon.json », « daemon.json validate unknown key »), systemd/systemd
    (« journald SystemMaxUse », « restart systemd-journald logs lost »), microsoft/WSL (« set-sparse corruption »,
    « sparseVhd »), hashicorp/nomad (« docker daemon restart task ») ; titres et premiers paragraphes lus
  - doc : https://docs.docker.com/build/cache/garbage-collection/ (builder.gc dans daemon.json, defaultKeepStorage) ;
    pilote docker de Nomad (journaux des tâches : json-file, max-file 2, max-size 2m par défaut) ;
    learn.microsoft.com/windows/wsl/wsl-config ([experimental] sparseVhd : « any newly created VHD ») et
    /windows/wsl/disk-space ; journald.conf(5) ; apt.conf(5) et /usr/lib/apt/apt.systemd.daily
  - essai local du 19/12 (Docker 29.10.1, ansible-core 2.22.1) : fusion d'un daemon.json existant (clés gardées,
    log-opts existant gardé), validation par `dockerd --validate`, second passage sans changement, essai à blanc propre
  - failles connues : sans objet (aucun nouveau binaire)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | dockerd plante (SIGSEGV) pendant le ramasse-miettes automatique du cache de construction ; sans live-restore, tous les conteneurs tombent | course dans cacheManager.DiskUsage de BuildKit (GC → prune → DiskUsage) | 29.9.2 rapporté ; même chemin que moby/buildkit #7154 et #7157 | possible : le ramasse-miettes est déjà actif par défaut depuis Docker 28.2 (moby #49899), notre réglage ne fait que borner sa taille | 4 | 1 | 4 | aucun réglage de plus ; Docker relancé par systemd ; un plantage se voit au journal et aux sondes Gatus des conteneurs ; version de Docker écrite dans l'inventaire | à écrire si elle arrive | moby/moby #54122 (ouverte) |
| 2 | Processeur et mémoire élevés après la mise à jour qui allume le ramasse-miettes par défaut | ramasse-miettes de BuildKit allumé par défaut (28.2.0) | 28.2.0 rapporté | faible : le cache de la tour est petit (5,6 Go, 0 actif) ; à lire dans l'eau (eau_cause) | 2 | 2 | 3 | taille gardée petite et fixe (defaultKeepStorage par machine), rien de plus | à écrire | moby/moby #50132 (ouverte), #49826 et PR #49899 |
| 3 | Réglages builder.gc avec filtres multiples refusés ou mal compris dans daemon.json | configuration du ramasse-miettes compliquée (politiques, filtres) ; champ KeepBytes renommé ReservedSpace avec BuildKit 0.17 | 27 et plus | non : seuls enabled et defaultKeepStorage sont posés (politiques par défaut dérivées) | 2 | 1 | 2 | aucune politique ni filtre ; validé par dockerd --validate avant d'être posé | tests/test_nettoyage_stockage.py | moby/moby #46864 (ouverte), #48639, #39601, #40086 |
| 4 | daemon.json réécrit : réglages perdus (data-root de la tour, journaux, registres) ou Docker qui ne démarre plus | réécriture au lieu d'une fusion ; fichier invalide | toutes | oui : daemon.json de la tour posé par docker_data_root | 5 | 2 | 2 | fusion récursive où l'existant l'emporte ; dockerd --validate ; ancienne version gardée à côté (backup) ; pas touché pendant la bascule de docker_data_root (repère arret_en_cours) | tests/test_nettoyage_stockage.py | moby/moby #54483, #40245 |
| 5 | dockerd plante au démarrage avec le pilote journald et des log-opts de json-file | log-opts non valides pour le pilote choisi | 29.x rapporté | non tant que le pilote est json-file ; réglé quand même | 4 | 1 | 3 | log-opts ajoutés seulement si le pilote est json-file ou local ; max-count jamais posé (moby #54483) | tests/test_nettoyage_stockage.py | moby/moby #53990, #54483 |
| 6 | Rotation des journaux sans effet sur les conteneurs déjà là | log-opts lus à la création d'un conteneur ; Docker ne les change pas sur un conteneur existant | toutes | oui : conteneurs compose de LiteLLM (VPS) et de Langfuse (tour) | 2 | 5 | 2 | dit dans l'inventaire (actif ou en attente) ; les conteneurs de Nomad ont déjà leur rotation (pilote docker de Nomad) | tests/test_nettoyage_stockage.py | moby/moby #37559 ; doc « Configure logging drivers » |
| 7 | Disque sparse de WSL2 corrompu, Ubuntu ne démarre plus (ERROR_FILE_CORRUPT) | disque de Windows plein pendant l'écriture d'un VHDX sparse | WSL 3.0.1 rapporté | oui si posé : disque C: du portable à 85 % | 5 | 3 | 4 | sparse NON posé (nettoyage_wsl_sparse: false, raison écrite) ; place rendue à Windows par compactage hors ligne, sur décision d'Ocyan | tests/test_nettoyage_stockage.py | microsoft/WSL #41837 (ouverte) |
| 8 | « Sparse VHD support is currently disabled due to potential data corruption » | Microsoft a désactivé le mode sparse ; --allow-unsafe true exigé | WSL 2.5 et plus | oui : même raison que la ligne 7 | 4 | 5 | 1 | pas de --allow-unsafe | tests/test_nettoyage_stockage.py | microsoft/WSL #13075 (fermée) |
| 9 | Le VHDX sparse ne rend pas toute la place (TRIM perdu) | vhdmp.sys ignore une partie des TRIM qui chevauchent un bloc déjà rendu | WSL 3.0.3 rapporté | oui si posé | 2 | 3 | 4 | sparse non posé ; l'inventaire du portable donne la taille du VHDX et la place utilisée dans Ubuntu | à écrire | microsoft/WSL #42179 (ouverte), #12103, #4699 |
| 10 | SystemMaxUse pas tenu exactement, ou confondu avec SystemKeepFree | journald compte des fichiers entiers ; limites calculées à la rotation | toutes | faible : marge de quelques fichiers | 1 | 3 | 2 | plafond relu par systemd-analyze cat-config et écrit dans l'inventaire avec la taille réelle (du) | tests/test_nettoyage_stockage.py | systemd/systemd #40210, #18780, #18353 |
| 11 | Historique des journaux plus court qu'avant | SystemMaxUse plus bas que la limite par défaut (10 %, 4 Gio au plus) | toutes | oui : voulu ; eau_cause lit 30 min de journal, très en dessous | 2 | 5 | 1 | 1 Gio (VPS, tour), 500 Mio (Ubuntu de WSL2) ; journald relancé par le gestionnaire (relance officielle) | tests/test_nettoyage_stockage.py | journald.conf(5) ; systemd/systemd #9519 |
| 12 | autoclean d'apt qui ne passe jamais | apt.systemd.daily ne tourne que par apt-daily-upgrade.timer, et APT::Periodic::Enable à 0 l'arrête | toutes | à lire : valeur relue par apt-config et écrite dans l'inventaire | 1 | 2 | 2 | fichier validé par apt-config -c ; inventaire relit la valeur | tests/test_nettoyage_stockage.py | apt.conf(5) ; /usr/lib/apt/apt.systemd.daily |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
