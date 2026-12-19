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
- Mise à jour 19/12 (session squelette, Claude ; coordination 19/12 08:53Z, décision prise pour Ocyan : maillage privé
  seulement, jamais public) : Langfuse (tour, 3100) et Ollama de honcho-ollama (tour, 11434) ajoutés pour le flux
  bertopic-groupes, que tout worker Linux de la file nomad peut prendre ; Gatus du VPS (8090) y était déjà. Lu dans le
  dépôt : commit 2dc4cc2 (web Langfuse mesuré sur 127.0.0.1:3100 le 17/12 20:47Z), roles/passage_litellm (tunnel
  langfuse-vers-vps sur 3100), roles/graphiti_tour (adresse d'Ollama lue dans Docker : port publié, sinon adresse du
  conteneur), outils/generer_registre.py (qwen déjà chargé une fois dans honcho-ollama), rôles de pare-feu (ufw
  seulement dans alimentation_portable, pour SSH du portable ; aucun sur le VPS ni la tour). Aucune recherche d'issues
  nouvelle : lignes 7 à 10 tirées du dépôt.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | La commande « recommandée » affichée par tailscale serve a une syntaxe refusée | message d'aide du client | ouverte | non : le rôle écrit sa propre forme, --bg --tcp=<port> tcp://127.0.0.1:<port> | 2 | 1 | 2 | forme écrite en entier dans roles/maillage_serve/tasks/main.yml | aucun | #14863 (titre, ouverte) |
| 2 | Serve sans effet vers un service lancé dans Docker | le conteneur n'écoute pas sur l'adresse relayée | ouverte | non pour Backstage : réseau de l'hôte, écoute 127.0.0.1:7007, la cible du relais | 3 | 2 | 3 | job backstage en network_mode host, backend.listen.host 127.0.0.1 | tests/test_backstage_nomad.py (7007 relayé et écouté sur 127.0.0.1) | #14559 (titre, ouverte) |
| 3 | Configuration de serve non gardée par le client | état chiffré dans le trousseau | macOS seulement | non : tour et VPS sous Ubuntu | 2 | 1 | 3 | le rôle relit « serve status --json » à chaque passage et repose un port manquant | aucun | #19933 (titre, ouverte) |
| 4 | Funnel et HTTPS de serve indisponibles avec Headscale | Headscale ne fournit ni Funnel ni certificats *.ts.net | toutes | non : TCP brut seulement, aucun certificat | 2 | 1 | 1 | mode --tcp, jamais --https ni funnel | aucun | juanfont/headscale #3435 (titre, ouverte) |
| 5 | Port du maillage déjà servi vers une autre cible | un port ne porte qu'un relais ; le rôle ne repose pas un port déjà présent | toutes | possible si 7007 était déjà relayé ailleurs sur la tour | 3 | 1 | 3 | ports uniques par machine dans maillage_serve_ports | aucun | lecture de roles/maillage_serve/tasks/main.yml |
| 6 | Relais lent (environ 5 fois plus lent qu'en direct) | proxy de serve en espace utilisateur | ouverte | faible : une interface web pour un seul utilisateur | 1 | 3 | 2 | aucun | aucun | #18307 (titre, ouverte) |
| 7 | Relais d'Ollama sans effet : honcho-ollama ne publie pas 11434 sur 127.0.0.1 ou 0.0.0.0 de la tour | son compose est celui de Honcho, hors de ce dépôt ; le rôle graphiti_tour prévoit déjà le cas où seule l'adresse du conteneur dans Docker répond | compose de Honcho | inconnu : la publication du port n'a pas été lue depuis cette session (les relevés d'amorçage interrogeaient 127.0.0.1:11434 de la tour) | 3 | 2 | 2 | le flux bertopic-groupes écrit la cause « vecteurs nomic-embed-text injoignable sur http://100.64.0.2:11434 depuis <machine> (relais tailscale serve…) » et son battement Gatus passe au rouge tout de suite ; remède alors : publier 127.0.0.1:11434 dans le compose de Honcho | tests/test_bertopic_groupes.py::test_services_injoignables_donnent_une_cause_qui_nomme_le_relais | roles/graphiti_tour/tasks/main.yml (port publié, sinon adresse) |
| 8 | Relais vers un port où rien n'écoute (Langfuse servi sur 3000) | entrée d'origine écrite avec le port par défaut du compose officiel de Langfuse, avant la mesure du 17/12 20:47Z (web publié sur 127.0.0.1:3100) | jusqu'au 19/12 | oui : 100.64.0.2:3000 ne menait à aucun Langfuse | 3 | 5 | 3 | port 3100, vérifié égal à passage_litellm_langfuse_port_tour (le port du tunnel langfuse-vers-vps) ; l'ancien relais 3000 reste dans tailscale serve (le rôle n'en retire aucun), sans effet | tests/test_bertopic_groupes.py::test_relais_du_maillage_pour_les_trois_services | commit 2dc4cc2, roles/passage_litellm/defaults/main.yml |
| 9 | Ollama ouvert au maillage sans authentification : un appareil du maillage pourrait y lancer un modèle de dialogue sur le CPU de la tour | l'API d'Ollama n'a pas de contrôle d'accès ; qwen y a déjà été chargé une fois | toutes | oui, limité : maillage privé des 3 appareils d'Ocyan, jamais public | 3 | 1 | 3 | relais sur l'adresse 100.64 de la tour seulement ; le flux n'appelle que /api/embed (nomic-embed-text, modèle de vecteurs) ; la règle « aucun LLM sur le CPU de la tour » reste | tests/test_bertopic_groupes.py::test_relais_du_maillage_pour_les_trois_services | outils/generer_registre.py (ligne 66 du registre) |
| 10 | Un service relayé devient joignable hors du maillage | écoute posée sur toutes les adresses (0.0.0.0) au lieu de l'adresse du maillage | toutes | non : tailscale serve n'écoute que sur les adresses du maillage de l'appareil, les services gardent leur écoute sur 127.0.0.1 ; aucun pare-feu n'est géré sur le VPS ni la tour (ufw seulement sur le portable, pour SSH), la restriction vient donc de l'adresse d'écoute | 4 | 1 | 2 | relais vers tcp://127.0.0.1:<port> seulement ; aucun 0.0.0.0 dans le rôle (test) | tests/test_bertopic_groupes.py::test_relais_du_maillage_pour_les_trois_services | tailscale.com/kb/1242 (lue le 18/12), roles/alimentation_portable |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
