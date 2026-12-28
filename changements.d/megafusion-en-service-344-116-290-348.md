## 28/12 : mégafusion — quatre modules EN SERVICE (molecule #344, nomad check_restart #116, cinq serveurs #290, prefect-automations #348) (FOCUS point 6)

Refs #796, registres 344/116/290/348. Nuit de mégafusion : quatre modules passés PROBATION/EN SERVICE (niveau >= 4.5),
tout relevé en direct sur le Prometheus de la tour (100.64.0.2:9095), jamais recopié d'une note.

- docs/SLO_MODULES.json #344 Molecule : preuve.canari pointe la nouvelle sonde Gatus molecule-temoin + sonde_canari
  nommée. Jumeau exact de conftest #158 / ansible-lint #345 / lychee #347 : le canari fait échouer exprès l'étape
  d'idempotence de Molecule sur un rôle témoin non idempotent, dans un conteneur jetable.
- nomad/jobs/canari-molecule.nomad.hcl : job périodique (cron 6 h, heure de Toronto), contrainte tour, python:3.12-slim,
  réseau hôte. Pousse le battement Gatus par python urllib (l'image n'a pas wget — piège : wget échoue en silence, le
  script sortait 0 sans pousser). CPU réservé 50 sans plafond dur (burst sur le CPU réel libre). Jeton Gatus dans la
  variable Nomad nomad/jobs/canari-molecule (jamais dans Git, dépôt public).
- roles/gatus_preuves/templates/56-modules.yaml.j2 : external-endpoint molecule-temoin (heartbeat 7 h) à côté de ses jumeaux.
- docs/SLO_MODULES.json #116 Nomad check_restart : preuves de vie installe/demarre fenêtrées sur 6 h (le canari clignote
  par conception — sa tâche s'arrête entre deux relances de 6 h — ce qui épinglait le module à 2) ; canari (relances
  réelles) intact. Monte à 5.0 en live.
- slo/nomad.yaml + docs/SLO_MODULES.json #290 cinq serveurs : SLI/demarre/repond/canari repointés de la jauge
  nomad.autopilot.* (publiée par le seul chef, clignote à 0 à chaque réélection même cluster sain, cf. #796) vers un
  signal fiable : au moins 4 des 5 votants Raft publient nomad_raft_appliedIndex ET un chef publie
  nomad_nomad_job_summary_running. L'alerte SloBudgetNomadQuorum s'éteint, 4.5t vert.
- slo/prefect-automations.yaml #348 : SLI events (dénominateur vector(1) — un démarrage à froid brûlait le budget et
  allumait l'alerte page) remplacée par la forme raw des SLO frères (uv/atop) :
  1 - avg_over_time((max(probe_success{job="canari-prefect-automation"}))[window:1m]). Sonde absente = série absente =
  ILLISIBLE (règle 3 de la charte), jamais une erreur par défaut. L'alerte page s'éteint, monte à 5.0.
- tests/test_preuves_nomad.py + tests/test_charte_v2.py : assertions repointées sur nomad_raft_appliedIndex (signal
  fiable) au lieu de la jauge autopilot retirée.

Déployé en direct sur la tour par régénération chirurgicale (sloth generate pour nomad + prefect-automations, re-render
de regles/niveaux.yml depuis les fiches avec jinja2 trim_blocks, un seul /-/reload). Aucun reconcile complet, aucun
Raft, aucune minuterie, mono-écrivain. Niveaux live vérifiés après : #344=4.5, #116=5, #290=4.5, #348=5.
