- FOCUS point 3 (l'eau) et [F-25] point 5 : le worker Prefect du portable passe dans l'Ubuntu de WSL2, en job Nomad
  Docker (groupe « conteneur » de nomad/jobs/prefect-worker.nomad.hcl) : image officielle prefecthq/prefect
  3.9.8-python3.12 figée par empreinte, cpu_hard_limit (4000 MHz de départ, réglés ensuite sur la mesure), files
  portable, commun et nomad, TruffleHog 3.100.1 par artifact à somme SHA-256 vérifiée. portable_linux annonce
  prefect_file=portable, prefect_limite=2 et prefect_conteneur=oui (métadonnées dynamiques du play « Jobs Nomad ») ; le
  groupe raw_exec « linux » l'écarte. L'agent Windows garde son worker jusqu'à la preuve que celui-ci travaille
  (issue #237). Test : tests/test_prefect_worker_conteneur.py (rouge sur main, vert ici).
