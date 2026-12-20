## 20/12 02:30Z : session Claude SQUELETTE, module 584 (BERTopic), mémoire des flux du worker linux

FOCUS point 2 (squelette). Issue #523. Après le passage sur la file « tour » (PR #646), le flux bertopic-groupes a été
tué par le noyau à 02:13Z (« Memory cgroup out of memory », cgroup de la tâche linux du job prefect-worker, 300 Mo).

- nomad/jobs/prefect-worker.nomad.hcl : groupe linux, memory_max = 3072 (réserve inchangée à 300 Mo).
- docs/erreurs_connues/prefect_worker.md : panne 38.
- tests/test_prefect_worker_memoire_flux.py : rouge sur main, vert sur la tête.
