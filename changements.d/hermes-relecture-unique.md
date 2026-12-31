## 31/12 : Prometheus relit ses règles une seule fois, sans faire attendre le passage GitOps (FOCUS point 6)

Issue #686. GitopsCommitTropLent (tour) : passage de #999 réussi mais long (590 s), dont 125 s d'attente de Prometheus.

- Cause, lue dans le journal de Prometheus : auto-reload relit à 09:16:17 ET, puis le POST /-/reload du rôle relit tout une
  2e fois à 09:17:25. Même doublon le 30/12 à 18:45 et le 31/12 à 00:04 et 03:40.
- roles/verite : plus de POST /-/reload vers Prometheus ; contrôle des règles de Sloth par /api/v1/query, car /api/v1/rules
  reste bloqué pendant la relecture (54 s mesurées).
- Alerte PrometheusRelectureEnEchec : une relecture refusée ne passe pas inaperçue.
- Limite : le passage de #999 serait resté au-dessus de 5 min même sans ces 125 s.
- ci/regles/regles.py : A_MIGRER_MAX passe de 13 à 12, comme la liste ; ce test échouait déjà sur main.
