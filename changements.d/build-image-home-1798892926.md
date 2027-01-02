## Focus point 6 — build d images raw_exec : HOME inscriptible

Les jobs de construction d images (shopify-mcp-image, honcho-mcp-image,
backstage-image) s executent en raw_exec sous godadmin, mais Nomad laisse HOME
sur /root. Depuis Docker 29.10.2 le CLI ne peut plus lire ni ecrire sa config
(/root/.docker interdit) : docker buildx build --push sort en Exit 125. Correctif
prouve : env { HOME = "${NOMAD_TASK_DIR}" } dans la tache image (repertoire
inscriptible). Debloque l image shopify-mcp, porte du module shopify-mcp vers EN
SERVICE, et protege les rebuilds futurs de honcho-mcp et backstage.

Refs #1143
