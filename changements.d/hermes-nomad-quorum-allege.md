# nomad-quorum : le chef lu sur un seul job

FOCUS point 3. Refs #836. L'objectif `nomad-quorum` de `slo/nomad.yaml` comptait les résumés de tous les jobs, minute par
minute, pour savoir si un chef existe. Il lit maintenant celui de `verite-prometheus` seulement : 2,27 s -> 0,012 s de
calcul sur 3 jours, même résultat. Le seuil et les alertes ne changent pas, l'historique non plus. Test :
`tests/test_nomad_quorum_allege.py`. Ne suffit pas à éteindre `TacheNomadAuBoutDeSaPart`.
