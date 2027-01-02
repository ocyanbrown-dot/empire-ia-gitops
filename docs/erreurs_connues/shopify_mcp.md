# Erreurs connues : shopify-mcp (module 176, GeLi2001/shopify-mcp + pont supergateway)

Base d'erreurs connues (Known Error Database, ITIL 4) ecrite AVANT l'installation, selon docs/RAPPELS.md [R-15] et
docs/PLAN_MISE_EN_SERVICE.md section 5.1. Une ligne par panne qui peut nous toucher.

- Versions figees : shopify-mcp 1.0.8 (23/02/2026, npm, MIT), supergateway 4.5.0 (npm), base node:22-bookworm-slim.
  Image construite dans le registre local 127.0.0.1:5000 (nomad/jobs/shopify-mcp-image.nomad.hcl ; ni shopify-mcp ni
  supergateway n'ont d'image publiee). shopify-mcp parle l'API Admin officielle de Shopify (version 2026-01 par defaut).
- Lu le : 01/01 ET, par : session agent-chantier (Claude).
- Sources lues :
  - code shopify-mcp : README, package.json, src/index.ts, src/lib/shopifyAuth.ts, src/tools/registry.ts (branche main) ;
    metadonnees npm (registry.npmjs.org/shopify-mcp, derniere 1.0.8).
  - pont : README et package.json de supercorp/supergateway, metadonnees npm (derniere 4.5.0, engines node >=20).
  - patron OpenBao : nomad/jobs/coffre-web.nomad.hcl et openbao.nomad.hcl (auth jwt-nomad, role lie au job_id).

| # | panne connue | cause | nous touche ? | gravite | reglage pose avant l'installation | test rouge |
|---|---|---|---|---|---|---|
| 1 | Le serveur quitte au demarrage (process.exit 1) | src/index.ts : sans SHOPIFY_ACCESS_TOKEN/MYSHOPIFY_DOMAIN, « Authentication credentials are required » / « MYSHOPIFY_DOMAIN is required » puis exit(1) | oui : les cles ne sont pas encore deposees | 4 | service DORMANT (count=0) tant que les cles ne sont pas dans OpenBao ; le lanceur attend les cles (re-essai 60 s) au lieu de lancer un serveur qui tombe | lanceur (boucle d'attente) |
| 2 | stdio seulement, pas de HTTP | src/index.ts : StdioServerTransport, aucun listener reseau | oui : Hermes (VPS) et le canari doivent l'atteindre par le maillage | 4 | pont supergateway (--outputTransport streamableHttp) expose /mcp sur l'adresse du maillage | canari (session MCP Streamable HTTP) |
| 3 | Jeton Shopify NON valide au demarrage | avec --accessToken/SHOPIFY_ACCESS_TOKEN statique, aucun appel a Shopify avant le 1er appel d'outil | oui : « up » ne prouve pas que le jeton marche | 3 | le canari APPELLE un outil de lecture (get-product-by-id/get-products) : vert seulement si un vrai produit revient (le travail, pas la reponse) | tests/test_shopify_mcp_canari.py |
| 4 | Aucune image publiee | ni Dockerfile amont, ni ghcr.io/Docker Hub pour shopify-mcp ni supergateway | oui | 2 | image construite et figee dans le registre local (honcho/backstage), versions epinglees + Renovate | — |
| 5 | Jeton Shopify fuite dans `ps` | passer --accessToken en ligne de commande l'expose dans la cmdline du process | oui si mal fait | 4 | le lanceur met les cles dans l'ENVIRONNEMENT ; supergateway les transmet a l'enfant shopify-mcp (jamais en argv) | — |
| 6 | cpu_hard_limit etrangle une app event-loop | une limite dure CPU envoie SIGTERM 143 a une app mono-thread (lecon #337) | oui (node, event loop) | 3 | cpu_hard_limit NON pose sur la tache shopify-mcp | lecture du job |
| 7 | Role OpenBao absent sur le vault vivant | le bloc initialize d'openbao.nomad.hcl ne rejoue qu'au bootstrap d'un stockage vide | oui : sur le vault vivant le role shopify-mcp n'existe pas encore | 3 | un seul lancement du one-shot openbao-administration generalise applique TOUS les roles en attente (dont shopify-mcp), idempotemment, depuis la source unique nomad/brouillons/openbao-roles.json ; en attendant, le lanceur reessaie sans rien casser | lanceur (login jwt-nomad) |
| 8 | Sonde Gatus dead-man permanente sur un module en attente | une external-endpoint sans battement = rouge, avec alerte | oui si on la pose avant que le canari puisse etre vert | 3 | ne PAS poser slo/ + verite_slo + external-endpoint tant que les cles manquent (comme #175/#177) ; pose a la bascule (section ci-dessous) | — |
| 9 | Egress npm absent au BUILD | la construction d'image fait `npm install -g` (fetch registry.npmjs.org) | oui si le reseau du build bloque npm | 2 | build sur la tour (egress internet) ; si bloque, ouvrir npm dans l'environnement de build | echec du job shopify-mcp-image |
| 10 | Port 8176 deja pris (reseau hote) | network_mode host + port statique | possible | 2 | `ss -ltnp` avant activation ; 8176 choisi libre (module 176) | lecture du job |

Pannes rencontrees apres l'installation (la base reste vivante) :

| date | panne | cause trouvee | ajoutee au role et au test |
|---|---|---|---|

## Bascule EN SERVICE (avec les cles d'Ocyan) — extraits prets

Le module est livre PRET mais dormant : service et canari a count=0, sans SLO/Gatus actifs (sinon alerte dead-man
permanente, panne 8). Quand Ocyan depose `store_domain` + `admin_token` dans `secret/data/fournisseurs/shopify` et que le
role OpenBao `shopify-mcp` est applique (openbao-administration), activer d'un coup :

1. Construire l'image : `nomad job run nomad/jobs/shopify-mcp-image.nomad.hcl` (pousse vers 127.0.0.1:5000).
2. Service en service : `shopify-mcp.nomad.hcl` -> `count = 1`. Canari : `canari-shopify-mcp.nomad.hcl` -> `count = 1`,
   et importer `taches/shopify_mcp_canari_jeton.yml` dans le play « Jobs Nomad ».
3. Ajouter `shopify-mcp` a `verite_slo` (roles/verite/defaults/main.yml) et poser **slo/shopify-mcp.yaml** :

```yaml
# Geré par GitOps. Objectif au format natif de Sloth (prometheus/v1), fiche docs/SLO_MODULES.json module 176.
version: prometheus/v1
service: shopify-mcp
labels:
  proprietaire: ocyan
slos:
  - name: shopify-mcp-travail
    objective: 99.0
    description: >-
      Part du temps ou le travail du module 176 est verifie vert par Gatus (canari-shopify-mcp) : une lecture temoin d'un
      produit de la boutique Shopify, passee par le chemin MCP du serveur (Streamable HTTP), rend un produit.
    sli:
      raw:
        error_ratio_query: >-
          1 - avg_over_time((min(gatus_results_endpoint_success{name=~"canari-shopify-mcp"}))[{{.window}}:1m])
    alerting:
      name: SloBudgetShopifyMcpTravail
      labels:
        objectif: shopify-mcp
      annotations:
        summary: 'SLO shopify-mcp : le travail du module 176 n''est plus verifie vert, le budget d''erreur brule trop vite.'
      page_alert:
        labels: {severity: page}
      ticket_alert:
        labels: {severity: ticket}
```

4. Sonde dead-man Gatus dans `roles/gatus_preuves/templates/56-modules.yaml.j2` (section `external-endpoints`),
   fenetre morte 70 min > cadence 30 min du canari :

```
  - {name: canari-shopify-mcp, group: modules, token: "${GATUS_TOKEN}", heartbeat: {interval: 70m}, alerts: [{type: custom, failure-threshold: 1}]}
```

5. Dans la fiche `docs/SLO_MODULES.json` #176, passer `preuve.travail` de `a_poser` a
   `{"sloth": [["shopify-mcp", "shopify-mcp-travail"]]}` (leve le plafond 4.0 vers 4.5/5 une fois la sonde verte).
