# Erreurs connues : rôle claude_code_router (musistudio/claude-code-router, paquet npm @musistudio/claude-code-router)

Base d'erreurs connues, [R-15]. Écrite le 18/12 au soir (19/12 UTC, issue #21) : la version n'était pas figée (npm prenait
la dernière au premier passage). Figée à 3.1.6, dernière version publiée sur npm (21/11), lue le 19/12. Le rôle reste
éteint (ccr_actif: false) : rien ne s'installe sur aucune machine tant qu'il l'est.

- Version figée : roles/claude_code_router/defaults/main.yml (ccr_version)
- Lu le : 18/12 21:40 ET, par : session Renovate (Claude)
- Sources lues : registre npm (versions et dates). Titres seulement : notes de version et issues non lues (GitHub non
  joignable depuis la session) ; à lire avant d'allumer le rôle.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Version déjà posée à la main différente de ccr_version | installation hors du dépôt avant que la version soit figée | toutes | à vérifier sur le VPS à l'allumage | 2 | 2 | 3 | npm installe la version déclarée (version: dans la tâche) | à écrire | notre installation |
| 2 | Format de config.json changé entre deux versions | config écrite par notre gabarit | toute montée | oui à l'allumage | 3 | 2 | 3 | mode vérifier avant allumage (commentaire du rôle) | à écrire | titres seulement |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
