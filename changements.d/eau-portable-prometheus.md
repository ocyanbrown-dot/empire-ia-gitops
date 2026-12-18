# Intégration : le CPU du portable dans Prometheus de la tour

Coordination 18/12 17:19Z, point 3 de l'eau : la part du portable se prouve par les exécutions Prefect finies (PR 156)
et par son CPU lu par le vérificateur indépendant. Prometheus de la tour lit windows_exporter du portable (job
`windows`, étiquette machine=portable) ; le pare-feu Windows du portable ouvre le port 9182 à la tour seule, en plus
du VPS. Test rouge d'abord : `tests/test_eau_portable_prometheus.py`.
