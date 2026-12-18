# Intégration : Python ouvert en tout temps sur la tour (Mitogen, FOCUS [F-12] point 2)

- Le rôle ansible_pull_tour installe mitogen 0.3.55 (mitogen-hq/mitogen, version officielle de PyPI) dans le venv
  /opt/empire-ansible de la tour et écrit le fichier d'environnement qui active la stratégie mitogen_linear.
- Même garde-fou que le VPS : un passage cassé (code autre que 0, 2 ou 75) renomme le fichier en .coupe.
