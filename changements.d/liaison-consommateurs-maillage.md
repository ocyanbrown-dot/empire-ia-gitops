## Consommateurs Prefect repointés sur le maillage (une seule réalité) — FOCUS point 3

Après le passage des workers au catalogue Nomad (#1031), les derniers consommateurs du serveur Prefect
codaient encore `http://127.0.0.1:4200/api` en dur. Sur la tour ce loopback est local, mais **sur le VPS il
passait par un tunnel autossh** (`-L 127.0.0.1:4200 → tour`, double-saut) : une liaison différente selon
l'appareil, donc deux réalités et un appareil qui dépend d'un tunnel.

Une seule variable partagée dit désormais où joindre Prefect, la **même de partout** :

```yaml
# group_vars/all.yml
prefect_api_maillage: "http://{{ nomad_serveur_adresse }}:4200/api"   # 100.64.0.2:4200, relais tailscale serve
```

Repointés sur cette variable (plus aucun `127.0.0.1:4200`) : `eau`, `verite` (API des Automations + canari
santé), `hermes_plugins`, `production_flux`, `prefect_worker`, et les sondes Gatus `prefect-worker-{tour,vps,
portable}` (rôle `gatus_preuves`). Le serveur Prefect est joint par son adresse du maillage (relais
`tailscale serve`, rôle `maillage_serve`), atteignable de tout le cluster — tour, VPS, portables, aucun exclu.

Effet : le tunnel autossh `prefect-vers-tour` (orphelin, retiré de `tunnels_autossh` mais encore en marche)
n'a plus aucun consommateur ; son retrait suit dans l'incrément B2 (repoint-avant-retrait, pour ne jamais
aveugler la supervision). Adresses inchangées pour Prometheus/Alertmanager (services locaux de la tour).

Refs : #1027
