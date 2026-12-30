### Hermes : deux alertes à cause connue ne reviennent plus avec chaque alerte nouvelle (FOCUS point 2, #724)

- roles/verite/templates/alertmanager.yml.j2 : groupe à part vers Hermes pour ReservationCpuFantome de vllm-sr (#956) et
  ServiceHorsNomad de polkit.service (#667). Elles restent en feu dans Prometheus et partent toujours sur ntfy.
- Les autres tâches Nomad et les autres services hors Nomad restent dans le groupe commun.
