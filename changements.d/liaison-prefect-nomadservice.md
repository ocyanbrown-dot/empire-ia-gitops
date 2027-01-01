## FOCUS point 3 — une seule réalité : le catalogue Nomad porte l'adresse, pas 24 jobs

**Liaison « la collectivité règne » (#1027), lot 1 : prefect-server + son exporteur.**

Avant, le bloc `service` de `prefect-server` annonçait `address = "127.0.0.1"`. Donc `nomadService
"prefect-server"` renvoyait une adresse inutilisable hors-tour, ce qui *obligeait* les consommateurs à coder
`http://100.64.0.2:4200` en dur. Deux vérités pour une même chose.

Maintenant :

- **`nomad/jobs/prefect-server.nomad.hcl`** — le service annonce `address = "${meta.maillage_ip}"`
  (= `100.64.0.2` tant qu'il est épinglé tour par sa base SQLite). Le serveur écoute toujours `127.0.0.1:4200` ;
  `tailscale serve` (rôle maillage_serve) relaie déjà `100.64.0.2:4200` à tout le cluster (vérifié live :
  `127.0.0.1:4200` **et** `100.64.0.2:4200` répondent `/api/health` HTTP 200 sur la tour). Aucun changement de
  bind, aucun risque pour le serveur à état ni pour le repli vers l'ancienne unité ; le play « Jobs Nomad » lit
  `/v1/service` puis témoigne `/api/health` à la nouvelle adresse (qui répond sur la tour).
- **`nomad/jobs/prometheus-prefect-exporter.nomad.hcl`** — `PREFECT_API_URL` sort du bloc `env` et vient d'un
  `template` qui lit `nomadService "prefect-server"`. L'adresse vit désormais à **un seul endroit**
  (l'enregistrement du service), et l'exporteur la suit si le serveur bouge.

L'adresse suit le nœud le jour où la base Prefect est externalisée (R-30 / #269 Litestream) et le service
dépinglé. Lots suivants (#1027) : `prefect-worker`, puis les autres services qui codent une IP du maillage en dur.

Réfs : #1027 (liaison), #362 (exporteur), #903 (prefect sous Nomad), #782 (adresse mesh).
