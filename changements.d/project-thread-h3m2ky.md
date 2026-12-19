- FOCUS point 3 : la tour sort aussi le magasin d'images de containerd du SSD (réglage officiel « root » de
  /etc/containerd/config.toml, même procédure que data-root : copie, vérification, relance, retrait). Le relevé du
  19/12 16:34Z avait arrêté la migration parce que les images de Docker 29 sont dans /var/lib/containerd.
- FOCUS point 2 : chaque passage vert écrit « Appliqué à HH:MM UTC » sur chaque PR fusionnée qu'il vient
  d'appliquer (API REST de GitHub, ansible.builtin.uri) : les chantiers sont réveillés par l'application au lieu de
  relire l'état (Ocyan 19/12 17:39Z, « Ansible pull doit écrire appliquer »).
- FOCUS point 5 : pièce maison nomad-alimentation.sh retirée. Le secteur seulement des portables Ubuntu vient du
  réglage natif de systemd déjà posé par le rôle nomad (ConditionACPower, règle udev), pour la classe « portable »
  donnée au groupe portables_ubuntu (group_vars). Le script ne tournait nulle part (groupe vide).
- FOCUS point 4 : SLO de 16 ansible-pull rouge, mesure de la cause d'abord. Le rappel officiel
  ansible.posix.profile_tasks (collection ansible.posix 2.2.2) donne la durée de chaque tâche d'un passage, recopiée dans
  etat/resume_gitops_tour.txt : un passage de la tour dure jusqu'à 1750 s sans dire où part le temps.

- OOM de la tour (FOCUS point 3, issue #593) : etat/oom_tour.txt réécrit à chaque passage du rôle langfuse_tour (borne
  réelle et NODE_OPTIONS du web par docker inspect, oom_kill de son cgroup, journal du noyau sur 3 h ou « illisible »,
  plus gros consommateurs de mémoire). zram0 refait avec l'algorithme du réglage (zstd) quand il diffère, seulement si
  la mémoire disponible reçoit ce qui revient de zram plus 1,5 Gio ; swap remis si la relance échoue.

- Passages de la tour (FOCUS point 3, issue #596) : sur la tour seulement, le passage root n'a plus de CPUQuota de 20 % ni
  de priorité basse (Nice 0, IO best-effort) et le passage utilisateur passe à Nice 0 et CPUWeight 100. Le VPS garde
  son plafond de 20 % et sa priorité basse ; les battements de la tour gardent CPUWeight 20.
