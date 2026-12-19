### Intégration : passage root de la tour débloqué à l'essai à blanc, résumé root lisible depuis le VPS

- Sonde gitops/racine-tour rouge « essai » à chaque passage (19/12 08:51:45Z) : l'essai à blanc échouait, rien
  n'était appliqué (déplacement root de sauvegarde-ssd, stockage de Docker sur le disque dur, réglages Nomad).
- Classe 1 : une tâche root qui lit ou écrit sous ~/empire-ia. Sur la tour, c'est un montage sshfs de godadmin que root
  ne peut pas lire (stat en « Permission denied ») : l'archive de bpftune (stat, joué à blanc) et la preuve de
  docker_data_root. bpftune : stat en failed_when: false, bpftune_archive_lisible garde la preuve et l'installation,
  constat bpftune_archive_illisible=<hôte> au résumé. docker_data_root : preuve dans /var/lib/empire-ia (0644).
- Classe 2 : `apt-cache policy bpftune` sauté à blanc (sortie vide) : l'essai prenait toujours la voie de l'archive.
  check_mode: false (lecture seule).
- Résumé root écrit ligne par ligne dans /var/lib/empire-ia/resume_gitops_racine_<hôte>.txt (dossier 0755, fichier
  0644), avec le nom des 3 premières tâches en échec au-dessus de leur erreur ; site.yml le recopie depuis la tour
  (etat/resume_gitops_racine_tour.txt sur le VPS), comme la preuve de docker_data_root. Le VPS garde aussi sa copie dans etat.
- Garde : tests/test_racine_essai.py relit chaque tâche root qui peut jouer sur la tour (portée de --tags root --limit tour).
