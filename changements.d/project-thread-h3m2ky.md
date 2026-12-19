- FOCUS point 3 : la tour sort aussi le magasin d'images de containerd du SSD (réglage officiel « root » de
  /etc/containerd/config.toml, même procédure que data-root : copie, vérification, relance, retrait). Le relevé du
  19/12 16:34Z avait arrêté la migration parce que les images de Docker 29 sont dans /var/lib/containerd.
