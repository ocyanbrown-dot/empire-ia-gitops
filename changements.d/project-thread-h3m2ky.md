- FOCUS point 3 : la tour sort aussi le magasin d'images de containerd du SSD (réglage officiel « root » de
  /etc/containerd/config.toml, même procédure que data-root : copie, vérification, relance, retrait). Le relevé du
  19/12 16:34Z avait arrêté la migration parce que les images de Docker 29 sont dans /var/lib/containerd.
- FOCUS point 2 : chaque passage vert écrit « Appliqué à HH:MM UTC » sur chaque PR fusionnée qu'il vient
  d'appliquer (API REST de GitHub, ansible.builtin.uri) : les chantiers sont réveillés par l'application au lieu de
  relire l'état (Ocyan 19/12 17:39Z, « Ansible pull doit écrire appliquer »).
- FOCUS point 5 : pièce maison nomad-alimentation.sh retirée. Le secteur seulement des portables Ubuntu vient du
  réglage natif de systemd déjà posé par le rôle nomad (ConditionACPower, règle udev), pour la classe « portable »
  donnée au groupe portables_ubuntu (group_vars). Le script ne tournait nulle part (groupe vide).
