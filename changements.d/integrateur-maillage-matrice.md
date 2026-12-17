# Intégration : preuve du maillage (Issue #37, point a)

Nouveau rôle maillage_preuve dans le play VPS du lot 9b : le VPS et la tour mesurent chaque autre appareil du maillage
(vps, tour, portable) : ping ICMP, chemin Tailscale (direct ou relais DERP), résolution du nom court (MagicDNS, point b) et
port de chaque service partagé (ssh, node-exporter, Nomad, NATS, Gatus, Prometheus, Alertmanager, Prefect, Langfuse,
Falco, Graphiti). Preuve etat/maillage.txt avec le compte joignable et MAILLAGE_OK à 100 %. Mesure seulement.
