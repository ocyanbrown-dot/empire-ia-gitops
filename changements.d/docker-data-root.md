### Intégration : stockage de Docker de la tour sur le disque dur, data-root officiel (FOCUS point 3, oui d'Ocyan 19/12 06:14Z)

- Ocyan 19/12 06:14Z : « Déplacer le stockage Docker avec les réglages officiels de Docker. Parfait aussi. » SSD de la
  tour (116 Go) à 96 % à 01:03 ET, dont environ 43 Go de Docker (37,8 Go d'images, 5,6 Go de cache de construction).
- Nouveau rôle root docker_data_root (play « Tour, stockage de Docker sur le disque dur », tags root, appliqué par la
  minuterie gitops_racine après son essai à blanc ; en essai, relevé seulement). Seulement sur la tour (son SSD plein
  et son disque dur /mnt/hdd). Réglage officiel `data-root` (docs.docker.com/engine/daemon/#daemon-data-directory)
  fusionné dans /etc/docker/daemon.json (clés existantes gardées, validé par `dockerd --validate` avant tout arrêt).
- Ordre : copie à chaud `rsync -aHAX --numeric-ids -x`, arrêt de docker.socket et docker.service, aucun montage sous
  /var/lib/docker exigé, copie finale `--delete`, vérification `rsync -aHAXn -x --checksum --itemize-changes --delete`
  à zéro ligne, data-root posé, complément systemd `RequiresMountsFor=/mnt/hdd/docker`, Docker relancé, DockerRootDir
  lu. Toute erreur pendant la bascule : daemon.json d'avant remis, Docker relancé sur l'ancien dossier (intact), repère
  echec (un seul passage rouge). Passage coupé pendant l'arrêt : le suivant remet l'état d'avant.
- Langfuse : ses 5 volumes sont des volumes « local » liés par bind au disque dur (/dev/sdb1 monté sur leurs _data) ;
  Docker les démonte à l'arrêt et les remonte lui-même sous /mnt/hdd/docker/volumes, sur les mêmes dossiers du disque
  dur. La copie (-x) ne les traverse pas. Tout autre montage sous /var/lib/docker, une ligne fstab qui y monte, le
  magasin d'images de containerd, live-restore ou un montage non permanent de /mnt/hdd = rien n'est fait, raison
  écrite dans la preuve.
- Retrait de l'ancien contenu seulement après : copie vérifiée, DockerRootDir sur le disque dur, conteneurs hors
  Nomad à redémarrage automatique (dont Langfuse) revenus, pilote docker de Nomad sain, volumes liés remontés sous le
  nouveau dossier sur les mêmes dossiers. Chemin littéral /var/lib/docker, `find -xdev -mindepth 1`, `rm
  --one-file-system` : le dossier reste, aucun montage traversé.
- Preuve etat/docker_data_root.txt sur la tour, recopiée sur le VPS par le premier play. Trivy saute /mnt/hdd/docker
  comme /var/lib/docker. Erreurs connues : docs/erreurs_connues/docker_data_root.md. Test : tests/test_docker_data_root.py.
