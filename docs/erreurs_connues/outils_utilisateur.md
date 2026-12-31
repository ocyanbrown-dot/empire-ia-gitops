# Erreurs connues : rôle outils_utilisateur (trufflesecurity/trufflehog, benbjohnson/litestream, restic/restic, D4Vinci/Scrapling)

Base d'erreurs connues, [R-15]. Écrite le 18/12 au soir (19/12 UTC, issue #21) quand les versions des trois binaires
sont passées dans des variables que Renovate voit. Aucune version n'a changé dans cette PR.

- Version figée : roles/outils_utilisateur/defaults/main.yml (trufflehog_version 3.100.1, litestream_version 0.5.21,
  restic_version 0.20.0, scrapling_version 0.5.4)
- Lu le : 18/12 21:40 ET, par : session Renovate (Claude)
- Sources lues : titres seulement. Les notes de version de GitHub ne sont pas joignables depuis la session qui a écrit
  ce fichier : elles seront lues dans la PR de Renovate qui proposera la prochaine version (Renovate les cite).

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Renovate monte la version sans la somme SHA-256 | Renovate ne sait pas lire une somme écrite à côté de la version | toute montée | oui : chaque PR de Renovate sur ces trois outils | 3 | 5 | 1 | <outil>_sha256_version doit valoir la version : la PR reste rouge tant que la somme officielle n'est pas relue | tests/test_renovate_couverture.py (test_somme_figee_suit_sa_version) | notre installation |
| 2 | Nom de l'archive changé par l'éditeur à une nouvelle version | l'adresse est construite à partir de la version | toute montée | oui : get_url renvoie 404 | 3 | 2 | 2 | adresse vérifiée par lychee sur chaque PR (outils/liens_roles.py) | barrière « liens » de la CI | notre installation |
| 3 | restic : un dépôt écrit par une version plus récente n'est plus lu par une plus ancienne | format du dépôt | retour en arrière | oui : sauvegardes de restic_sauvegarde | 4 | 1 | 3 | jamais de retour en arrière sans lire les notes de version | à écrire | titres seulement |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 31/12 | ansible-pull en code 2 sur le VPS : « The checksum … did not match » (trufflehog 3.101.0) | Renovate (#140) a monté trufflehog_version sans trufflehog_sha256 ; la CI ne joue pas tests/test_renovate_couverture.py quand seuls des .yml ou .hcl changent | somme officielle relue ; test_somme_figee_suit_sa_version existe, à brancher en CI |
