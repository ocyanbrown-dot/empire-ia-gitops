# Intégration : services locaux servis sur le maillage (Issue #37, point c)

Nouveau rôle maillage_serve (play root, hôtes du maillage) : Gatus (VPS 8090), Prefect (4200), Alertmanager (9093) et
Langfuse (3000) de la tour, qui n'écoutent que sur 127.0.0.1, sont servis sur l'adresse 100.64 de leur appareil par
tailscale serve --tcp (client officiel). Rien sur l'IP publique ni sur le réseau local ; l'écoute des services ne change pas.
