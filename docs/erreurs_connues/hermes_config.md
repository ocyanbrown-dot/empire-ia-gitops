# Erreurs connues : rôle hermes_config (NousResearch/hermes-agent, config.yaml)

Base d'erreurs connues, [R-15]. Écrite le 19/12 avant d'ajouter des règles approvals.deny ([F-24]).

- Version : celle installée sur le VPS (~/.local/bin/hermes)
- Lu le : 19/12 20:45 ET, par : session GitOps (Claude)
- Sources lues : recherche GitHub (gh api search/issues) sur NousResearch/hermes-agent : « approvals deny » (506),
  « config.yaml reload » (501), « cron approve command blocked » (188). Titres seulement : à confirmer par la lecture
  des issues avant la prochaine montée de version.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Une commande refusée par un cron est relancée sans limite | le refus sans surveillance n'enregistre pas le disjoncteur | ouverte | oui : nos règles deny peuvent refuser une commande d'un battement ou d'un cron, et la relance charge le VPS | 4 | 3 | 3 | aucun encore : surveiller hermes-gateway dans eau_pointes_vps.txt | à écrire | #162235 (titre) |
| 2 | `hermes -z` approuve toute commande dangereuse même en approvals.mode manual | mode -z | ouverte | à vérifier : approvals.deny est appliqué avant tout mode d'approbation selon notre lecture du 17/12 | 4 | 2 | 3 | règles deny (pas le mode) | tests/test_anciens_workers_arretes.py | #164768 (titre) |
| 3 | La migration de config corrompt config.yaml (« {} » en colonne 1) | suppression d'une clé seule sous un bloc commenté | v56 vers v57 | oui à une montée de version | 4 | 2 | 3 | config.yaml relu après écriture par le rôle | à écrire | #164823 (titre) |
| 4 | Le garde de cycle de vie bloque des commandes sans raison (fichier de plus de 1 Mio, heredoc) | limites du lecteur | ouverte | oui : faux refus possibles | 2 | 2 | 4 | aucun | à écrire | #160847 (titre) |
| 5 | Changement de config.yaml pas vu par la passerelle sans redémarrage | pas de rechargement à chaud | ouverte | non pour approvals.deny (relu à chaque commande, lecture du 17/12) ; oui pour d'autres clés | 2 | 3 | 3 | aucun | à écrire | #48693 (titre) |
