## 31/12 : Prometheus ne relit ses règles que si elles ont changé (FOCUS point 6)

Issue #686. GitopsCommitTropLent (tour, 548 s) et SloBudgetAnsiblePullPassage à 11:41Z : passage de #995 réussi mais long
(502 s). Tâche la plus longue : la relecture de Prometheus, 58 s. Elle coûtait aussi 57 s au passage suivant (#996), dont
aucun objectif n'avait changé.

- roles/verite/tasks/main.yml : relecture seulement si Sloth, un objectif (posé ou retiré) ou une configuration a changé.
  Un passage coupé avant la relecture est rattrapé par config.auto-reload de Prometheus (30 s, déjà actif).
- Limite : un commit qui change un objectif paie toujours la relecture ; ce changement seul ne l'amène pas sous 5 min.
- Test : tests/test_relecture_prometheus_si_change.py, 2 échecs sur main, 6 verts ici.
