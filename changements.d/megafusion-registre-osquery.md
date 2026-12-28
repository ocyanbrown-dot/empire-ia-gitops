## Mégafusion : #48 registre-coherence + #112 osquery (vraie détection) → PROBATION EN SERVICE (FOCUS point 6)

Deux modules poussés EN SERVICE avec une VRAIE preuve métier, déjà vérifiée en direct (dépôt == live).

### #48 registre-coherence (Refs #769)
Nouveau job Nomad `registre-coherence` (batch périodique TOUR, toutes les 15 min, raw_exec root) : il lit le registre
`docs/SLO_MODULES.json` (modules « décidé » non retirés) ET `empire:module:niveau` de Prometheus, calcule l'écart
(modules oubliés + orphelins) et la fraîcheur, puis écrit le relevé dans le collecteur textfile de node_exporter de la
tour (`empire_registre_rc`, `empire_registre_ecart`, `empire_registre_fiches_decidees`, `empire_registre_modules_live`,
`empire_registre_oublies`, `empire_registre_orphelins`, `empire_registre_dernier_calcul_horodatage`). Non destructeur
(patron Trivy #114). SLO `slo/registre.yaml` (objectif 99 %) : rc == 0 ET relevé frais (< 75 min) ET écart == 0. Preuve
LIVE : écart = 0 (216 fiches décidées ↔ 216 séries de niveau).

### #112 osquery — canari de DÉTECTION reconnecté (Refs #330)
Le canari `canari-osquery` (plante une fausse pièce maison dans /run, la RETROUVE via la table `file` d'osquery, puis la
retire) poussait vers un endpoint Gatus jamais déclaré → sa preuve n'arrivait pas à Prometheus (module illisible = 5
malgré un niveau affiché). Le job est codifié ici (`nomad/jobs/canari-osquery.nomad.hcl`, horaire au lieu de quotidien,
raw_exec root) et écrit désormais un relevé node_exporter textfile `empire_osquery_canari_ok` /
`empire_osquery_canari_horodatage` (aucun secret, aucune dépendance Gatus). La fiche pointe la preuve de détection sur
cette métrique. Preuve LIVE : `empire_osquery_canari_ok{machine="tour"}` = 1 (pièce retrouvée), illisible 5 → 0.
