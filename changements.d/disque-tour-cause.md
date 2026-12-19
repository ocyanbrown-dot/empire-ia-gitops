### Intégration : qui remplit le disque de la tour (92,2 %), lu sans root

- 19/12 05:08Z, Prometheus : disque de la tour occupé à 92,2 % (DisquePresquePlein), VPS 86,6 %, portable 84,6 %.
- Le relevé etat/machine_<machine>.txt ajoute les dossiers de premier niveau de la racine, docker system df et le
  dossier de données de Nomad (volumes hôtes dynamiques), sans root. Aucune suppression : la cause d'abord.
