## 01/01 : #585, le canari du serveur MCP Prometheus attend la fin d'un remplacement (FOCUS point 6)

Panne du 02/01 03:10Z (22:10 le 01/01 à Toronto) : Nomad remplace `prometheus-mcp` (processus démarré à 03:09:56Z), le
canari passe à 03:10:00Z, n'essaie qu'une fois et pousse rouge jusqu'au passage suivant, 10 min plus tard. Résultat :
alerte `SondeGatusRouge` sur `slo-prometheus-mcp`, alors que le serveur répondait de nouveau au relevé de 03:11:05Z.

- `roles/verite/files/prometheus_mcp_canari.py` : une connexion refusée, coupée ou sans réponse est retentée, 13 essais
  espacés de 10 s (2 min de pauses). Une erreur HTTP, un outil en erreur ou une mesure vide restent rouges tout de suite.
- Exigence gardée : un serveur absent au-delà de ces essais pousse rouge. La sonde HTTP `prometheus-mcp` continue de voir
  les coupures courtes.
- Test rouge sur main puis vert : `tests/test_prometheus_mcp_canari_reprise.py`.

Ce correctif ne règle pas la cause du remplacement : la tour manque de place réservable (#723).
