## Intégration : l'interface de Prefect s'ouvre depuis le maillage

Ocyan 18/12 19:02Z « Je veux voir en live l'activité ». Ouverte depuis le portable (http://100.64.0.2:4200), l'interface
affichait « Unable to connect to Prefect server » : elle appelait l'API sur 127.0.0.1, l'appareil lui-même. Réglage
officiel de Prefect 3, `PREFECT_SERVER_UI_API_URL`, posé dans l'unité du serveur (tour) : http://100.64.0.2:4200/api.
L'écoute reste 127.0.0.1, tailscale serve relaie le port sur le maillage (rôle maillage_serve). Seul le rôle
prefect_serveur est rejoué ; le serveur redémarre une fois.
