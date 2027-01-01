## 31/12 : flywheel MCP — graphiti activé pour les sessions (boucle compounding) (FOCUS point 5)

Le rôle `repartiteur` câble les serveurs MCP de l'empire au projet des sessions (`~/travail/sessions`,
`roles/repartiteur/tasks/nfs_serveur.yml`) pour que la boucle lise ses métriques et sa mémoire de faits
**par MCP officiel au lieu de curl brut** (rien de maison). `graphiti` (#364) était déclaré dans le `.mcp.json`
de projet mais **absent de `repartiteur_sessions_mcp_actifs`** : une session headless (sans TTY) le sautait donc
en silence. #364 étant passé EN SERVICE (fiabilité prouvée, preuve 6 h rallongée, PR #1013), on le déclare et on
l'active (`[prometheus, graphiti]`). Fusion jamais clobber ; jamais dans `~/.claude/settings.json` ni le job
claude-rc (TABOU). Deuxième moitié du flywheel : se souvenir (graphiti) s'ajoute à voir (prometheus-mcp).

Refs #900
