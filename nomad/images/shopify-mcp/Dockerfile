# Image du module 176 shopify-mcp : serveur MCP tiers GeLi2001/shopify-mcp (npm « shopify-mcp », stdio) + supergateway
# (pont stdio -> Streamable HTTP, supercorp/supergateway). Aucun des deux n'a d'image publiee (verifie via npm, aucun
# Dockerfile amont) : on la construit et on l'heberge dans le registre local 127.0.0.1:5000, comme honcho-mcp/backstage
# (Ocyan 22/12). Ce n'est pas une piece maison : code tiers empaquete, seulement pas publie en image.
#
# SOURCE DE VERITE de cette image. Le job nomad/jobs/shopify-mcp-image.nomad.hcl en garde une COPIE inline (un job
# raw_exec ne peut pas lire un fichier de l'hote, hashicorp/nomad #11902) : garder les deux en phase (memes versions).
# Node 22 couvre shopify-mcp (>=18) et supergateway (>=20). Versions figees, suivies par Renovate.
# renovate: datasource=docker depName=node
FROM node:22-bookworm-slim

# renovate: datasource=npm depName=shopify-mcp
# renovate: datasource=npm depName=supergateway
RUN npm install -g shopify-mcp@1.0.8 supergateway@4.5.0 \
 && npm cache clean --force

# Pas d'ENTRYPOINT : le job Nomad lance « node /local/lancer.mjs », qui lit les cles dans OpenBao puis exec supergateway
# (qui sert shopify-mcp en Streamable HTTP). Les binaires shopify-mcp et supergateway sont sur le PATH (install -g).
