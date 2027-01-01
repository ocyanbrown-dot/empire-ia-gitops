## Déclouer RSSHub (module 337) vers le maillage (any-to-any) — suite de #1027

Sert le **FOCUS point 3** ([F-03], l'eau = Nomad, répartition de charge) : en retirant l'épingle, Nomad peut placer
RSSHub là où il y a de la place (équilibre entre machines), au lieu de le clouer sur la tour.

RSSHub était épinglé à la tour (`constraint ${node.unique.name} = tour`) et écoutait `127.0.0.1:1200`
(`LISTEN_INADDR_ANY=false`), avec des consommateurs qui codaient cette adresse en dur. Il est sans état
(`CACHE_TYPE=memory`) : rien ne justifiait l'épingle. Motif #1027 prouvé par Prefect appliqué — la collectivité règne,
l'adresse vit à un seul endroit (l'enregistrement du service) et les consommateurs la lisent par `nomadService`.

- `nomad/jobs/rsshub.nomad.hcl` : pin `node.unique.name` RETIRÉ ; contraintes `${attr.driver.docker}`,
  `${meta.maillage_ip} is_set`, `${node.class} != leger` (plafond VPS 55 %, [F-18]) ; `network { port "http" { static = 1200 } }` ;
  `service.address = ${meta.maillage_ip}` ; `LISTEN_INADDR_ANY=true` (écoute 0.0.0.0, le maillage répond). Nomad peut
  désormais placer RSSHub sur la tour, un portable ou portable_linux — jamais le VPS.
- `nomad/jobs/rsshub-flux.nomad.hcl` (sonde de travail du SLO) : reste épinglée tour pour le SEUL tunnel gatus-vers-tour
  `127.0.0.1:18090` ; `RSSHUB_URL` vient maintenant de `nomadService "rsshub"` → la sonde suit RSSHub où qu'il soit
  placé. C'est la preuve any-to-any du module : le SLO `rsshub-travail` reste vert quelle que soit la machine de RSSHub.
- `nomad/jobs/prefect-worker.nomad.hcl` (groupe linux) : injecte `RSSHUB_URL` depuis `nomadService "rsshub"` dans
  l'environnement du worker (même motif que `PREFECT_API_URL`), `change_mode=noop` pour ne jamais couper un flux en cours.
  Le flux Horizon #336 (file tour, épinglé pour son état `etat/horizon_vus.json`) suit ainsi RSSHub par le maillage.
- `roles/prefect_worker/tasks/horizon.yml`, `defaults/main.yml`, `files/horizon_veille.py` : l'adresse de RSSHub n'est
  plus une variable du déploiement (`--rsshub` retiré) ; elle vient de l'environnement du worker. Test aligné.
- `roles/verite/files/rsshub_flux.py`, `roles/gatus_preuves/templates/56-modules.yaml.j2`, `docs/SLO_MODULES.json`
  (sli_requete #337) : prose alignée sur le maillage, plus aucune adresse `127.0.0.1:1200`.

Validé : `nomad job validate` rc 0 sur les 3 jobs (un avertissement `shutdown_delay` préexistant et bénin) ;
`python3 ci/regles/regles.py verifier` vert (64 identifiants, avertissements connus F-07/F-11/R-27/R-30/R-33) ;
pytest `test_rsshub_flux.py`, `test_horizon_veille.py` et les tests worker statiques (`test_liaison_worker_catalogue`,
`test_prefect_worker_memoire_flux`, `test_anciens_workers_arretes`, `test_reequilibreur`…) passent. Le module 337 reste
EN SERVICE (niveau 5) ; le SLO `rsshub-travail` est inchangé.

Refs #1077
