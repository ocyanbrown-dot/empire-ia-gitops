## Focus point 6

shopify-mcp Stage A (cablage). `shopify-mcp.nomad.hcl` et `canari-shopify-mcp.nomad.hcl`
passent `count = 0` -> `count = 1` ; `taches/shopify_mcp_canari_jeton.yml` est importe
dans le play Jobs Nomad de `site.yml`. Aucun SLO, aucune sonde dead-man (panne #8) :
la fiche #176 reste niveau 1 tant que le canari n'a pas prouve un vrai produit Shopify.

Refs #1145
