### Prometheus lit l'agent Nomad de l'Ubuntu du portable, chef du cluster (FOCUS point 4, #239)

- etat/nomad_lecture.txt 19:00Z : 3 serveurs Nomad vivants, chef = portable_linux (port HTTP 4656). Prometheus ne lisait
  Nomad que sur le port 4646 : les mesures publiées seulement par le chef (autopilot, job_summary, raft.peers) manquaient,
  slo-nomad rouge à 19:05Z (Gatus). Cible ajoutée (verite_nomad_agents_ports_propres, lue dans host_vars).
- tests/test_prometheus_lit_le_chef_nomad.py (rouge sur main), test_nomad_plafonds suit la 4e cible.
