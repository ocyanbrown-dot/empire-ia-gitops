## 23/12 01:25Z : slo, l'objectif prometheus-mcp lit l'histogramme natif (FOCUS point 6)

L'objectif lisait `prom_mcp_tool_call_duration_seconds_count`, absente de Prometheus sur 7 jours : le serveur est lu en
histogramme natif. Résultat : aucune mesure, alerte SondeSansMesure en feu. Le total se lit maintenant avec
`histogram_count`. Requête essayée en direct : 71 appels sur 1 h, 0 échec. Test : tests/test_prometheus_mcp_histogramme.py.
Refs #706.
