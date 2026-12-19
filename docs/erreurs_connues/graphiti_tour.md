# Erreurs connues : rôle graphiti_tour (getzep/graphiti mcp_server, FalkorDB)

Base d'erreurs connues, [R-15]. Écrite le 18/12 au soir (19/12 UTC, issue #21) : un commentaire placé entre la ligne
« # renovate: » de FalkorDB et sa valeur cachait FalkorDB à Renovate. Le commentaire est monté au-dessus ; la version
ne change pas (v4.24.1, même empreinte).

Relu le 19/12 pour le passage en jobs Nomad (Ocyan 19/12 02:32Z, « c'est mieux d'être lancé avec Nomad ») : lignes 3 à
11. Le serveur MCP et la preuve deviennent les jobs Nomad graphiti et graphiti-preuve ; FalkorDB reste en compose
(ligne 3).

- Version figée : zepai/knowledge-graph-mcp dans nomad/jobs/graphiti.nomad.hcl et graphiti-preuve.nomad.hcl (local
  graphiti_image_mcp) ; falkordb/falkordb dans roles/graphiti_tour/defaults/main.yml (graphiti_tour_image_falkordb) ;
  Nomad 2.1.1 (clients de la tour et du VPS).
- Lu le : 18/12 21:40 ET, par : session Renovate (Claude) ; relu le 19/12 vers 00:00 ET, par : session graphiti-nomad
  (Claude)
- Sources lues : etat/graphiti_cause.txt (cité dans le rôle) ; PR 87 ; renovate.json (règle des images qui gardent des
  données).
  - issues (gh api search/issues, 19/12) : repo:getzep/graphiti « mcp docker health », « mcp SERVER__HOST »,
    « mcp falkordb password », « mcp config.yaml environment », « CONFIG_PATH », « invalid_at » ; repo:hashicorp/nomad
    « docker healthcheck deployment unhealthy », « nomadVar template blocked missing variable », « template file sandbox
    source escapes », « periodic prohibit_overlap batch », « docker network_mode host static port », « docker mount bind
    relative local file », « docker healthchecks disable » ; repo:FalkorDB/FalkorDB « docker volume appendonly » ;
    32 issues lues.
  - code lu : drivers/docker/driver.go de hashicorp/nomad (montages « volume » et chemins de l'hôte refusés sans
    « volumes { enabled = true } ») ; build/docker/run.sh de FalkorDB v4.24.1 (navigateur lancé avec HOSTNAME=0.0.0.0).

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | FalkorDB 6.x ne relit pas le volume écrit par 4.x (« effects buffer is version 2, this build reads 3 ») | format des effets du graphe | 4.x vers 6.x | oui, vécu le 17/12 (PR 73, retour PR 87) | 5 | 4 | 3 | montée de FalkorDB approuvée à la main seulement (renovate.json, images qui gardent des données) ; migration du volume avant | à écrire | etat/graphiti_cause.txt |
| 2 | FalkorDB invisible pour Renovate | commentaire entre « # renovate: » et la valeur | avant le 19/12 | oui, corrigé ici | 3 | 5 | 5 | ligne « # renovate: » juste au-dessus de la valeur | tests/test_renovate_couverture.py | notre installation |
| 3 | La base FalkorDB ne peut pas passer en job Nomad sans réglage du client : le pilote docker refuse un volume Docker nommé ou un chemin de l'hôte (« volumes are not enabled ») | sécurité par défaut du pilote docker (plugin docker, volumes.enabled = false) ; en réseau de l'hôte, le navigateur de FalkorDB écoute sur 0.0.0.0 (run.sh) | Nomad 1.x et 2.x ; FalkorDB v4.24.1 | oui : les données sont dans le volume graphiti_falkordb_donnees | 5 | 5 | 2 | FalkorDB reste dans le compose (même service, même volume, rien recréé) ; seul le serveur MCP et la preuve passent en Nomad. Étape suivante, à part : host_volume du client (passage root, redémarre l'unique serveur Nomad) pointé sur ce volume, port 16379 publié sur un host_network de bouclage, bascule avec l'arrêt du compose AVANT le premier démarrage par Nomad | tests/test_graphiti_nomad.py (le compose garde falkordb et son volume) | drivers/docker/driver.go ; run.sh v4.24.1 |
| 4 | CONFIG_PATH ignoré : le serveur lit toujours le config.yaml par défaut de l'image | --config a une valeur par défaut toujours vraie qui écrase CONFIG_PATH | mcp_server 1.x (ouverte) | oui : le job rend config.yaml dans son allocation | 4 | 5 | 3 | le fichier rendu est monté sur /app/mcp/config/config.yaml (chemin par défaut), comme le compose | tests/test_graphiti_nomad.py | getzep/graphiti #1736 |
| 5 | Un gabarit de job ne lit pas un fichier de l'hôte hors de l'allocation (« template source path escapes alloc directory ») | bac à sable des gabarits (disable_file_sandbox = false par défaut) | Nomad 1.2.4 et après | oui : le mot de passe est dans ~/.config/empire/graphiti.env (0600) | 4 | 5 | 2 | le rôle lit le fichier 0600 (no_log) et le pose dans la variable Nomad nomad/jobs/graphiti, que seul ce job lit ; le bac à sable reste fermé pour tous les jobs | tests/test_graphiti_nomad.py (aucun secret dans les jobs, nomadVar) | hashicorp/nomad #11902 |
| 6 | Sonde Docker de l'image fausse (elle vise 0.0.0.0 et le port par défaut) : tâche vue malsaine | HEALTHCHECK de l'image | toutes | oui : le serveur n'écoute que sur 100.64.0.2:8020 | 3 | 4 | 3 | healthchecks { disable = true } dans les deux jobs ; santé par le bloc service (même /health, sur le maillage) | tests/test_graphiti_nomad.py | hashicorp/nomad #14068 |
| 7 | Port 8020 tenu par l'ancien conteneur : la tâche Nomad ne peut pas écouter | deux serveurs sur la même adresse pendant la bascule | bascule du 19/12 | oui, une fois | 2 | 5 | 1 | play Graphiti après le play « Jobs Nomad » ; le rôle arrête l'ancien conteneur, relance l'allocation, attend /health et l'allocation en marche, sinon redémarre l'ancien conteneur ; bloc restart de 20 essais par 30 min ; port 8020 réservé dans Nomad | tests/test_graphiti_nomad.py | notre installation |
| 8 | Après un redémarrage du client, une exécution périodique docker à gabarit reste « running » et les suivantes sont sautées (prohibit_overlap) | variable du gabarit absente à la reprise | Nomad 2.1.1 (ouverte, notre version) | oui, si la variable nomad/jobs/graphiti-preuve disparaissait | 3 | 2 | 3 | la variable n'est jamais purgée (posée à chaque passage) ; gabarits change_mode noop ; le battement Gatus graphiti-preuve rougit après 7 h sans preuve | battement Gatus graphiti-preuve | hashicorp/nomad #28867 |
| 9 | clear_graph ne vide rien (session asynchrone sur un pilote synchrone) | graph_data_operations.clear_data | signalé avec Neo4j (ouverte) | peut-être : la preuve vide son groupe canari à chaque passage | 2 | 2 | 3 | la preuve juge les faits relus, pas le vidage ; un vieux fait resté invalide garde la règle vraie | preuve_graphiti.py --tester (ci/verifs.sh) | getzep/graphiti #848 |
| 10 | add_memory répond « succès » mais l'épisode est perdu | file d'épisodes sans retour d'erreur | mcp_server 1.x (ouverte) | oui | 3 | 2 | 4 | la preuve relit les épisodes et les faits (get_episodes, search_memory_facts) avant de juger : un épisode perdu = preuve rouge | battement Gatus graphiti-preuve | getzep/graphiti #1707 |
| 11 | --host et --port de la ligne de commande ignorés ; adresses d'écoute fixées dans le compose officiel | apply_cli_overrides ; compose officiel | mcp_server 1.x | oui : on écoute sur le maillage seulement | 3 | 4 | 2 | SERVER__HOST et SERVER__PORT dans l'environnement du job (passent avant config.yaml et l'image) | tests/test_graphiti_nomad.py | getzep/graphiti #1333, #2087 |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
