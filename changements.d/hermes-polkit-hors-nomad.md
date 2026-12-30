### Hermes : ServiceHorsNomad ignore polkit.service (FOCUS point 6, #667)

- roles/verite/templates/regles_verite.yml.j2 : polkit ajouté aux exclusions. Service d'autorisations d'Ubuntu, lancé à la demande
  par D-Bus : absent quelques heures après un redémarrage, il passait pour un service nouveau le lendemain.
- roles/verite/templates/alertmanager.yml.j2 : sous-route provisoire de polkit (PR 959) retirée, elle ne sert plus.
- Test promtool service_hors_nomad.yml : rouge sans l'exclusion, vert avec.
