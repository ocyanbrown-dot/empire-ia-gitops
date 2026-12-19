### Intégration : Graphiti (364), serveur MCP et preuve de travail en jobs Nomad ; FalkorDB reste en compose avec ses données

- Ocyan 19/12 02:32Z : « pars graffiti pour la mise en service, la vraie mise en service… c'est mieux d'être lancé avec
  Nomad. On veut pas loader encore une fois le VPS ». [R-18], [R-21], [F-25].
- nomad/jobs/graphiti.nomad.hcl : job service, pilote docker, image officielle zepai/knowledge-graph-mcp 1.1.5-standalone
  figée par empreinte (ligne « # renovate: »). Réseau de l'hôte, écoute sur 100.64.0.2:8020 comme avant (Hermes, Gatus
  graphiti-sante et maillage_preuve inchangés), port 8020 réservé dans Nomad, bloc service avec /health (check_restart),
  update avec auto_revert. Contrainte écrite : la tour, où sont le volume graphiti_falkordb_donnees, l'adresse du
  maillage, le tunnel GLM et Ollama. config.yaml et FALKORDB_PASSWORD viennent de la variable Nomad nomad/jobs/graphiti
  (gabarits nomadVar, relance à chaque changement) ; config.yaml monté sur le chemin par défaut (getzep/graphiti #1736).
- nomad/jobs/graphiti-preuve.nomad.hcl : job batch périodique (03:17, 09:17, 15:17, 21:17 Toronto, prohibit_overlap),
  même image, même script preuve_graphiti.py (variable nomad/jobs/graphiti-preuve avec le jeton Gatus), aucun nouvel
  essai. Remplace la minuterie systemd graphiti-preuve.
- Rôle graphiti_tour : FalkorDB seul dans le compose (même service, même volume, rien recréé) ; pose les deux variables
  Nomad par l'API /v1/var (no_log, seulement si elles diffèrent) ; bascule : arrête l'ancien conteneur graphiti-mcp,
  relance l'allocation, attend /health et la tâche Nomad en marche, sinon redémarre l'ancien conteneur et s'arrête en
  échec. Une fois Nomad en service : conteneur orphelin retiré du compose, graphiti-preuve.timer et .service arrêtés,
  désactivés et masqués, première preuve lancée par periodic/force.
- site.yml : le play Graphiti passe après « Jobs Nomad » (bascule dans le même passage que la soumission) ; la cause
  d'un échec lit aussi le conteneur Nomad et « nomad job status graphiti ».
- ci/regles/hors_nomad_a_migrer.txt : les deux unités de la preuve sortent (19 restent). renovate.json : le gestionnaire
  des jobs Nomad lit aussi « étiquette@sha256 ». docs/SLO_MODULES.json (osquery voit graphiti-mcp-<allocation>),
  docs/REGISTRE_MODULES.md, docs/RENOVATE_COUVERTURE.md (et la ligne Trivy qui manquait).
- docs/erreurs_connues/graphiti_tour.md : lignes 3 à 11 (issues lues le 19/12). tests/test_graphiti_nomad.py.
- Reste à faire (ligne 3 des pannes connues) : FalkorDB en job Nomad, qui demande un réglage du client (host_volume sur
  graphiti_falkordb_donnees, host_network de bouclage pour 127.0.0.1:16379 et 13000), passage root qui redémarre le
  serveur Nomad, puis l'arrêt du compose AVANT le premier démarrage par Nomad.
