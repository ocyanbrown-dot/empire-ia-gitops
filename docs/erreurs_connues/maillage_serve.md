# Erreurs connues : maillage_serve, « tailscale serve --tcp » (tailscale/tailscale)

Base d'erreurs connues (Known Error Database, ITIL 4), [R-15]. Écrite le 18/12 au soir (19/12 03:00Z) quand le rôle,
antérieur à [R-15], reçoit un nouveau port : Backstage (job Nomad backstage, 127.0.0.1:7007 de la tour) servi sur
100.64.0.2:7007. Le rôle relaie en TCP brut un port de l'adresse du maillage vers 127.0.0.1 (tailscale serve --bg
--tcp=<port> tcp://127.0.0.1:<port>), sans certificat, donc compatible Headscale ; il ne pose un port que s'il manque
dans « tailscale serve status --json ».

- Version figée : client Tailscale des paquets d'Ubuntu de chaque machine (pas de version figée par ce rôle)
- Lu le : 18/12 22:05 ET, par : session GitOps (Claude), sous-tâche Backstage par Nomad
- Sources lues :
  - issues : recherche GitHub (gh api search/issues, is:issue) sur tailscale/tailscale : « serve tcp forward
    localhost » (19), « serve --bg tcp » (42), « serve config lost after reboot » (9), « serve --tcp headscale » (10),
    « serve tcp port already in use » (66), « serve status json TCP » (61), « serve --tcp not working linux » (75) ;
    5 premiers titres de chaque recherche ; juanfont/headscale « tailscale serve » (134, 5 premiers titres)
  - doc : tailscale.com/kb/1242/tailscale-serve (forme --tcp et --bg)
  - failles connues : sans objet

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | La commande « recommandée » affichée par tailscale serve a une syntaxe refusée | message d'aide du client | ouverte | non : le rôle écrit sa propre forme, --bg --tcp=<port> tcp://127.0.0.1:<port> | 2 | 1 | 2 | forme écrite en entier dans roles/maillage_serve/tasks/main.yml | aucun | #14863 (titre, ouverte) |
| 2 | Serve sans effet vers un service lancé dans Docker | le conteneur n'écoute pas sur l'adresse relayée | ouverte | non pour Backstage : réseau de l'hôte, écoute 127.0.0.1:7007, la cible du relais | 3 | 2 | 3 | job backstage en network_mode host, backend.listen.host 127.0.0.1 | tests/test_backstage_nomad.py (7007 relayé et écouté sur 127.0.0.1) | #14559 (titre, ouverte) |
| 3 | Configuration de serve non gardée par le client | état chiffré dans le trousseau | macOS seulement | non : tour et VPS sous Ubuntu | 2 | 1 | 3 | le rôle relit « serve status --json » à chaque passage et repose un port manquant | aucun | #19933 (titre, ouverte) |
| 4 | Funnel et HTTPS de serve indisponibles avec Headscale | Headscale ne fournit ni Funnel ni certificats *.ts.net | toutes | non : TCP brut seulement, aucun certificat | 2 | 1 | 1 | mode --tcp, jamais --https ni funnel | aucun | juanfont/headscale #3435 (titre, ouverte) |
| 5 | Port du maillage déjà servi vers une autre cible | un port ne porte qu'un relais ; le rôle ne repose pas un port déjà présent | toutes | possible si 7007 était déjà relayé ailleurs sur la tour | 3 | 1 | 3 | ports uniques par machine dans maillage_serve_ports | aucun | lecture de roles/maillage_serve/tasks/main.yml |
| 6 | Relais lent (environ 5 fois plus lent qu'en direct) | proxy de serve en espace utilisateur | ouverte | faible : une interface web pour un seul utilisateur | 1 | 3 | 2 | aucun | aucun | #18307 (titre, ouverte) |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
