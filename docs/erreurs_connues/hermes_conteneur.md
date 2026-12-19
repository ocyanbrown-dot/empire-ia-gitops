# Erreurs connues : Hermes dans son image Docker officielle, job Nomad du VPS (nousresearch/hermes-agent)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT la bascule, selon docs/RAPPELS.md [R-15] et
docs/PLAN_MISE_EN_SERVICE.md section 5.1. Oui d'Ocyan 19/12 16:01Z : « pour la ref de l'image docker de hermes, oui fait
le » ; condition du même message : « En autant que rien ne brise ». Lot C de docs/NOMAD_PARTOUT.md (issue #239).

- Version figée visée : nousresearch/hermes-agent v1.0.6, la version qui tourne sur le VPS (pyproject.toml de
  ~/.hermes/hermes-agent lu le 19/12 11:40 ET), index multi-plateforme
  sha256:31757ca295c4f050a47c2712bf9f2dcb5bc5d0ce3478c9709aa730d81388638b (Docker Hub, lu le 19/12) ; v1.0.7 existe.
- Lu le : 19/12 11:45 ET, par : session fait maison (Claude)
- Sources lues :
  - doc officielle de Hermes v1.0.6 sur le VPS : user-guide/docker.md (volumes, gateway supervisé par s6, droits,
    journaux, dépannage), user-guide/configuration.mdx (backends du terminal, SSH), features/plugin-catalog.md
  - ~/.hermes/config.yaml vivant (19/12 11:30 ET) : chemins de l'hôte utilisés par Hermes
  - issues : à lire avant la bascule (recherche GitHub refusée sur NousResearch/hermes-agent depuis cette session)

Le service systemd --user hermes-gateway n'est pas une pièce maison : config.yaml porte
`gateway.service_install_choice: install`, c'est l'unité posée par Hermes lui-même (`hermes gateway install`). La bascule
vers l'image se fait pour [F-27] (tout en job Nomad, Hermes contraint au VPS), pas pour retirer une pièce maison.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant la bascule | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Sessions et mémoire corrompues | deux gateways sur le même dossier de données (« Never run two Hermes gateway containers against the same data directory ») | toutes | oui : l'unité hermes-gateway tourne ; un job soumis avant son arrêt ferait deux gateways | 5 | 4 | 3 | aucun fichier .nomad.hcl de Hermes dans nomad/jobs avant la bascule (le play « Jobs Nomad » soumet tout fichier) ; bascule = arrêt de l'unité, puis job, puis retour écrit | à écrire avec le job | docker.md, Persistent volumes |
| 2 | Les commandes de Hermes ne trouvent plus ansible, claude, git ni ~/empire-ia | terminal.backend local : dans l'image, les commandes tournent dans le conteneur | toutes | oui : battement, cron et kanban lancent des commandes sur le VPS | 5 | 5 | 2 | terminal.backend ssh vers godadmin@100.64.0.1 (TERMINAL_SSH_HOST, TERMINAL_SSH_USER, clé dans /opt/data/home/.ssh), réglage officiel | à écrire | configuration.mdx, SSH Backend |
| 3 | Crochets refusés au lancement | chemins de l'hôte dans hooks (/home/godadmin/.local/bin/garde-opa, /usr/bin/python3 …/garde_fait_avec_preuve.py, /home/godadmin/.hermes/agent-hooks/*.py) absents du conteneur | toutes | oui : 4 crochets, dont trois pièces maison (issue #19) | 4 | 5 | 2 | crochets maison remplacés d'abord (issue #19) ; garde-opa : binaire OPA monté en lecture seule au même chemin | à écrire | config.yaml vivant |
| 4 | Serveurs MCP en stdio qui ne démarrent plus | binaires de l'hôte (rea et node sous ~/.local, github-mcp-server, instagram sous ~/empire-ia/vole) | toutes | oui : 5 serveurs stdio | 3 | 5 | 2 | serveurs passés en HTTP (jobs Nomad, comme graphiti et prometheus) ou npx/uvx dans l'image (doc « Installing more tools ») | à écrire | config.yaml vivant, docker.md |
| 5 | Fournisseur claude-subscription-directsdk-experimental sans identifiants | l'abonnement Claude est lu sur l'hôte (emplacement à lire avant la bascule) | toutes | oui : c'est le cerveau de Hermes | 5 | 4 | 4 | emplacement lu, puis monté sous /opt/data/home ; essai d'un tour avant d'arrêter l'unité | à écrire | config.yaml vivant (model.provider) |
| 6 | Fichiers refusés (« Permission denied ») | le conteneur tourne en UID 10000, ~/.hermes appartient à godadmin | toutes | oui | 3 | 5 | 1 | PUID et PGID de godadmin ; le premier démarrage re-possède les fichiers une fois (.hermes-uid-remap) | à écrire | docker.md, Troubleshooting |
| 7 | Chemins absolus /home/godadmin/.hermes et /home/godadmin/empire-ia de config.yaml introuvables | les données sont montées sur /opt/data | toutes | oui : skills.external_dirs, crochets, plugins | 3 | 5 | 2 | ~/.hermes monté sur /opt/data ; ~/empire-ia/skills monté en lecture seule au même chemin | à écrire | config.yaml vivant |
| 8 | Route webhook « alertes » muette | platforms.webhook écoute 100.64.0.1:8644 (maillage) | toutes | oui | 3 | 4 | 3 | réseau de l'hôte (network_mode host) | à écrire | config.yaml vivant |
| 9 | VPS au-dessus de 30 % au tirage de l'image et au premier démarrage | image Python 3.14 avec ses extras ; re-possession des fichiers | toutes | oui : plafond du VPS ([F-18]) | 3 | 3 | 3 | tirage hors des heures de battement ; cpu_hard_limit ; mesure etat/eau.txt pendant la bascule | à écrire | docker.md, Resource limits |
| 10 | Base state.db en WAL abîmée | montage qui traverse une machine virtuelle | toutes | non : montage local ext4 du VPS | 4 | 1 | 4 | aucun | aucun | docker.md, Filesystem requirements |

Ordre de bascule proposé (chaque étape prouvée avant la suivante, retour écrit à chaque étape) :

1. Remplacer d'abord les crochets et le plugin maison qui dépendent de l'hôte (issue #19) et passer les serveurs MCP stdio
   en HTTP : Hermes de l'hôte continue de tourner pendant ce temps, rien ne s'arrête.
2. Lire où vit l'abonnement Claude du fournisseur directsdk (ligne 5) ; poser la clé SSH du backend ssh (ligne 2).
3. Essai : l'image figée lancée une fois en `hermes chat -q` (pas de gateway, donc pas de 2e gateway) contre une copie de
   ~/.hermes, pour un tour complet.
4. Bascule : unité hermes-gateway arrêtée et masquée, puis job Nomad hermes (service, contraint au VPS, ligne « # vps :
   cerveau de Hermes »), sonde de vie, et retour : job arrêté, unité démasquée et relancée.

Pannes rencontrées après la bascule (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
