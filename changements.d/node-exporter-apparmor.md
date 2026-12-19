### node-exporter en Docker : collecteur systemd hors du profil AppArmor de Docker (FOCUS point 3, #239)

- Cause lue sur le VPS le 19/12 10:30Z : le profil AppArmor docker-default refuse au conteneur de parler à D-Bus, le
  collecteur systemd vaut 0. Résolution upstream (prometheus/node_exporter#3117) : conteneur sans confinement AppArmor,
  comme le binaire en raw_exec qu'il remplace.
