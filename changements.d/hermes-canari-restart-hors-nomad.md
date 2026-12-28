### Hermes : ServiceHorsNomad ignore le canari canari-restart.service (FOCUS point 6, #667)

- roles/verite/templates/regles_verite.yml.j2 : canari-restart ajouté aux exclusions. Cette unité factice est tenue par le job
  Nomad canari-restart (module 109) pour tester systemd ; elle ne peut pas devenir un job Nomad.
- Test promtool service_hors_nomad.yml : rouge sans l'exclusion, vert avec (promtool 3.17.0, tour, 28/12 20:14Z).
