## 01/01 : #585 serveur MCP Prometheus — SLI de travail recâblé sur un canari réel (FOCUS point 6)

Le module 585 (serveur MCP du projet Prometheus, `prometheus/prometheus-mcp`) flappait au seuil EN SERVICE sans cause
côté serveur. Diagnostic : son SLI « travail » (`slo/prometheus-mcp.yaml`, objectif `prometheus-mcp-outils-reussis`)
mesurait TOUS les appels d'outils MCP — `prom_mcp_tool_calls_failed_total` / `prom_mcp_tool_call_duration_seconds` sans
filtre `tool_name`. Les requêtes CLIENTES mal formées (matchers ou PromQL faux) que le serveur rejette À RAISON
comptaient comme des pannes du serveur → ratio 1 j ≈ 1,17 % collé au-dessus du budget 1 %, indépendamment des
redémarrages. Anomalie : tous les frères événementiels (librosa, scrapling, redisvl) mesurent leur CANARI contrôlé, pas
le trafic client ad hoc (charte niveau 5 condition b : « le travail, pas la réponse »).

Correctif (aligné sur la convention des frères + canari durci, NON-affaiblissant : une vraie panne du chemin
MCP→Prometheus casse encore le SLO) :

- **Canari réel** : `nomad/jobs/prometheus-mcp-canari.nomad.hcl` réécrit de MCP Inspector (npx/Docker, appelait
  `build_info`, des métadonnées de build) en sonde raw_exec Python (`roles/verite/files/prometheus_mcp_canari.py`,
  stdlib seule, sur la tour). Elle ouvre une session MCP (Streamable HTTP, `100.64.0.2:8021/mcp`), appelle l'outil
  `query` avec une **vraie** requête `count(up)`, et ne pousse le battement Gatus `canari-prometheus-mcp` en vert que si
  le chemin MCP→Prometheus rend une mesure numérique finie ; sinon rouge avec la raison. Bonus : plus d'image Node de
  1,8 Go retéléchargée à chaque passage (issue 826/730, OOM de npx) — raw_exec Python, aucune image.
- **Endpoint Gatus** : `canari-prometheus-mcp` (dead-man 35 min) déclaré dans
  `roles/gatus_preuves/templates/56-modules.yaml.j2` (external-endpoints).
- **SLI** : `slo/prometheus-mcp.yaml` passe de `events` (compteurs globaux) à `raw` lisant le battement du canari
  (forme frère `1 - avg_over_time((min(gatus_results_endpoint_success{name=~"canari-prometheus-mcp"}))[{{.window}}:1m])`).
  Le nom de l'objectif (`prometheus-mcp-outils-reussis`) et le couple Sloth de `preuve.travail` sont conservés.
- **Fiche** `docs/SLO_MODULES.json` #585 : `preuve.canari`, `sli_requete`, `verificateur` et `sonde_canari` passés à la
  forme canari-Gatus (`preuve.travail` inchangée).
- Script + jeton Gatus posés dans la variable Nomad du job par `taches/prometheus_mcp_canari_jeton.yml` (importé par le
  play « Jobs Nomad »). Logique `mesure_ok` testée rouge/vert (`tests/test_prometheus_mcp_canari.py`, [F-16]).
- Tests de l'ancien design retirés ou recâblés : `test_prometheus_mcp_histogramme.py` (SLI compteur histogramme) et
  `test_canari_mcp_image_slim.py` (image Node) supprimés — leur objet a disparu ; `test_prometheus_mcp.py`,
  `test_canaris_334_585.py` et `test_alertes_gitops_avancee.py` recâblés sur le canari réel.

Preuve live : une session MCP sur `100.64.0.2:8021/mcp` rend `count(up)` = `{} => 47 @[…]` — une vraie mesure (47
cibles). Réversible : un job, un script, un endpoint Gatus, un SLI ; aucune donnée touchée, le serveur MCP (585) lui-même
inchangé.
