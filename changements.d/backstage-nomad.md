### Intégration : Backstage (110) et son PostgreSQL (392) en job Nomad, catalogue des fiches des modules (FOCUS point 3, [F-19])

- Ocyan 18/12 18:13Z « Donc, j'ai dit oui à tout. » et 19/12 02:32Z « lancer aussi la mise en service de Backstage…
  c'est mieux d'être lancé avec Nomad. On veut pas loader encore une fois le VPS ». Fondateur n° 3 de [F-19].
- nomad/jobs/backstage.nomad.hcl : job service, un groupe, deux tâches Docker en réseau de l'hôte. PostgreSQL 18.7
  (image officielle postgres, tag@sha256, sous approbation du tableau de Renovate) en sidecar prestart, 127.0.0.1, port
  choisi par Nomad ; Backstage 1.55.2 (ghcr.io/backstage/backstage, seule image publiée par le projet : create-app et
  Dockerfile officiels) sur 127.0.0.1:7007, servi sur http://100.64.0.2:7007 par tailscale serve (maillage_serve).
- Placement : volume hôte dynamique backstage-postgres (nomad/volumes/, plugin mkdir intégré à Nomad, créé une fois
  par le play Jobs Nomad, jamais supprimé) ; Nomad pose le groupe là où vivent les données. Contraintes écrites avec
  leur raison : VPS écarté (plafond 30 %), volume sur la tour (données sur un seul disque).
- Catalogue : une entité par module de docs/SLO_MODULES.json (581), titre, description (raison d'être, mission,
  question live) et les 13 champs de la charte en annotations empire-ia/*. Lu au commit qui a changé les fiches en
  dernier (NOMAD_VAR_fiches_commit) : une fiche changée = nouvelle allocation au passage suivant. Rendu par le gabarit
  de Nomad ; essai local : 583 entités acceptées par les validateurs officiels de @backstage/catalog-model.
- Mot de passe de PostgreSQL : généré sur le contrôleur (0600), rangé une fois dans les variables de Nomad (?cas=0),
  lu par nomadVar. Jamais dans Git. Chaque tâche ajoutée au play a failed_when false et un délai : rien ne peut faire
  échouer le passage ; un job non placé attend.
- renovate.json : le gestionnaire des jobs Nomad lit aussi « étiquette@sha256:… ».
- Pannes connues : docs/erreurs_connues/backstage.md (16 lignes), maillage_serve.md, nomad.md lignes 15 et 16.
  tests/test_backstage_nomad.py (rouge sur main, vert ici).
- Étapes suivantes (pas dans cette PR) : 1) image construite avec Tech Insights (227) et le plugin Prometheus de Roadie
  (393), par un job Nomad batch, figée ; 2) scorecards jsonfc sur les 13 annotations, qui bloquent EN SERVICE ;
  3) plugin Prometheus branché sur http://100.64.0.2:9095 ; 4) sonde backstage-catalogue (Gatus) et fiches 227, 392,
  393 dans docs/SLO_MODULES.json. Niveau au registre inchangé (DÉCIDÉ) : il suit la charte, après une vraie mesure.
