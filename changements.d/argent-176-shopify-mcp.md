## 01/01 : #176 shopify-mcp bâti et PRÊT, dormant en attente des clés d'Ocyan (FOCUS point 6)

Module consommateur ARGENT #176 (boutique Shopify pour Hermes) amené de niveau 1 (fiche « sonde à poser ») à **prêt à
basculer en service**. Serveur MCP communautaire empaqueté **GeLi2001/shopify-mcp** (npm `shopify-mcp`, MIT) — rubrique
natif/officiel > maison : il passe par l'**API Admin officielle de Shopify** avec un jeton d'accès. Le MCP *hébergé* de
Shopify (mcp.shopify.com, OAuth storefront) est le module distinct #245, pas celui-ci. `Refs #329` (issue de suivi du module 176).

Pourquoi dormant, pas EN SERVICE : GeLi2001/shopify-mcp parle **stdio** et **quitte (exit 1) sans clés** ; elles vivent
dans OpenBao (`secret/data/fournisseurs/shopify` : `store_domain`, `admin_token`), **déposées par Ocyan**. Sans elles, le
plein service est impossible — plafond honnête 4.x, aucun affaiblissement de SLI. Tout le câblage est bâti pour basculer
d'un coup le jour du dépôt (voir `docs/erreurs_connues/shopify_mcp.md`, section « Bascule »).

- **Serveur** (`nomad/jobs/shopify-mcp.nomad.hcl`, `count=0`) : lit les clés dans OpenBao **au runtime** (patron
  coffre-web, non réinventé : identité de charge Nomad → `auth/jwt-nomad/login` rôle `shopify-mcp` → lecture KV v2
  `secret/data/fournisseurs/shopify`), les met dans l'environnement, puis **supergateway** (pont stdio → Streamable HTTP)
  sert shopify-mcp sur le maillage, `/mcp`, port 8176. Aucune clé en dur ni dans l'image ni dans le job ; le jeton passe
  par l'environnement (jamais en argv, pas de fuite `ps`). Service `nomadService` adresse `${meta.maillage_ip}` (liaison
  any-to-any #1027) ; Hermes et le canari le découvrent par là. `count=1` avant les clés : la tâche reste UP et réessaie
  la lecture OpenBao toutes les 60 s (preuve de câblage), sans lancer un serveur qui tomberait.
- **Image** (`nomad/jobs/shopify-mcp-image.nomad.hcl` + `nomad/images/shopify-mcp/Dockerfile`) : ni shopify-mcp ni
  supergateway n'ont d'image publiée → construite et hébergée dans le registre local 127.0.0.1:5000 (patron
  honcho-mcp/backstage, code tiers empaqueté, pas maison). Versions figées (shopify-mcp 1.0.8, supergateway 4.5.0,
  node 22), suivies par Renovate.
- **Sonde de travail** (`roles/verite/files/shopify_mcp_canari.py`, job `canari-shopify-mcp.nomad.hcl` `count=0`) : client
  MCP indépendant (stdlib) qui ouvre une session Streamable HTTP et appelle l'outil de lecture (`get-product-by-id` sur
  le GID témoin, sinon `get-products`) ; ne pousse le battement Gatus `modules_canari-shopify-mcp` en **vert que si un
  vrai produit revient** (le travail, pas la réponse). Logique `produit_ok` testée rouge/vert hors ligne
  (`tests/test_shopify_mcp_canari.py`, sans serveur ni paquet tiers). Script + jeton Gatus + GID témoin posés dans la
  variable Nomad du job par `taches/shopify_mcp_canari_jeton.yml`.
- **OpenBao** (`nomad/jobs/openbao.nomad.hcl`) : policy `shopify-lecture` (read `secret/data/fournisseurs/shopify`) et
  rôle jwt-nomad `shopify-mcp` (lié au `nomad_job_id` shopify-mcp) ajoutés au bloc `initialize` (bootstrap). **Dépendance**
  (comme coffre-web) : sur le vault vivant, appliquer ce rôle **une fois** via le job `openbao-administration` — tap Ocyan.
- **Fiche** `docs/SLO_MODULES.json` #176 : nom de sonde aligné sur `canari-shopify-mcp`, fenêtre du canari corrigée
  (`last_over_time[2h]` > cadence 30 min, dead-man 70 min ; l'ancien `max_over_time[1h]` < 70 min était illisible).
  `sli_requete` décrit la sonde vivante (lecture d'un produit) ; `preuve.travail` reste `a_poser` (plafond honnête tant
  que la sonde n'a pas de clés).

Réversible : jobs `count=0`, aucune donnée touchée, aucun service permanent allumé, aucune alerte posée. `slo/` +
`verite_slo` + sonde Gatus dead-man NON activés (ils pageraient en boucle sur un module en attente — patron #175/#177) ;
extraits prêts et bascule documentée dans `docs/erreurs_connues/shopify_mcp.md`.
