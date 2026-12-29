## 29/12 : flywheel MCP — prometheus-mcp câblé au projet des sessions (FOCUS point 6)

Refs #900.

Ocyan (29/12) : « branche-toi au système pour t'aider à l'aider … lancer la machine pour de vrai pour qu'elle
puisse s'auto-améliorer ». La session claude-rc n'avait AUCUN serveur MCP câblé (`mcpServers={}` dans
`~/.claude-rc/.claude.json`) : la boucle lisait Prometheus par curl brut. On câble **prometheus-mcp** (#585, EN
SERVICE niveau 5, répond à un `initialize` MCP en direct) au PROJET des sessions.

Posé par GitOps, par le rôle `repartiteur` (tâche `nfs_serveur` = la tour, qui sert `~/travail` en NFS et où
`~/travail/sessions` vit réellement ; les clients le voient par le montage). JAMAIS par le job `claude-rc` (double
TABOU : toute divergence de son spec redémarre les sessions). Deux fichiers de projet, écrits **fusionnés (jamais
clobber)** pour conserver un serveur ajouté à la main par une session (`claude mcp add`) :
`~/travail/sessions/.mcp.json` (serveur `prometheus`) et `~/travail/sessions/.claude/settings.json`
(`enabledMcpjsonServers`, auto-approbation en mode headless, sans quoi une session sans TTY saute le MCP en silence).

**graphiti** (#364) NON câblé pour l'instant : son MCP ne répond pas à un `initialize` (intermittent, dernière
`graphiti-preuve` en échec). La demi-écriture du flywheel (écrire les acquis dans un Graphiti partagé) attend la
reprise de fiabilité de #364.

Comportement inchangé côté code : seuls un `.yml` de tâches et un `defaults` changent (aucun fichier sous
`roles/*/files`, `roles/*/templates` en `.py`/`.sh`, `outils/` ou `ci/`), donc pas de preuve rouge/vert exigée (F-16).
