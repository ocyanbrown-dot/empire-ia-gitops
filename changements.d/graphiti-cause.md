## Intégration : cause de l'échec de Graphiti relevée à chaque passage raté

Quand FalkorDB ou le serveur MCP de Graphiti n'est pas sain, le rescue du play écrit l'état Docker, les 5 derniers
résultats de la sonde de santé et la fin du journal de chaque conteneur dans etat/graphiti_cause.txt (VPS), lignes
pouvant porter un secret retirées. Le 17/12 à 21:15 ET, FalkorDB 6.2.1-redis était « unhealthy » après 24 s sans
autre détail : ce relevé donne la vraie cause avant toute autre modification.
