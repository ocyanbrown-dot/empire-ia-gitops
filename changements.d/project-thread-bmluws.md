### Nomad : preuve de niveau 5 des fiches 42 (Nomad) et 290 (trois serveurs) (FOCUS point 4, #239)

- Ocyan 19/12 18:04Z : « Répare!!! [...] Je veux du concret MAINTENANT ». slo/nomad.yaml (format natif de Sloth) :
  nomad-placement (allocations en attente sur en attente + en marche) et nomad-quorum (tolérance d'Autopilot au moins
  1), mesures publiées par le chef de Nomad (nomad/leader.go et nomad/autopilot.go v2.1.1, lus le 19/12).
- Canari de 42 : job batch périodique canari-nomad (toutes les heures, image officielle prom/node-exporter --version,
  cpu_hard_limit, hors VPS), compté par nomad_nomad_job_summary_complete{parent_id="canari-nomad"}. Canari de 290 :
  panne réelle (le portable qui dort), tolérance tombée puis revenue dans les 7 jours ; sinon ILLISIBLE.
- tests/test_preuves_nomad.py (rouge sur main), test_charte_v2 suit le nouvel objectif de 290, Gatus slo-nomad.
