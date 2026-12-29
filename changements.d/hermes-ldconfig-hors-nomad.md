### Hermes : ServiceHorsNomad ignore ldconfig.service (FOCUS point 6, #667)

- roles/verite/templates/regles_verite.yml.j2 : ldconfig ajouté aux exclusions. C'est une unité du paquet systemd d'Ubuntu, lancée
  une fois au démarrage qui suit une mise à jour, puis laissée « active » (RemainAfterExit) ; elle ne peut pas devenir un job Nomad.
- Test promtool service_hors_nomad.yml : rouge sans l'exclusion, vert avec.
