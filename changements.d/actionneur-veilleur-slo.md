# Veilleur d'unités — niveau 5 EN SERVICE (actionneur MAPE-K Execute) — FOCUS point 6

Refs #1035.

Fait suite à la PR #1037, qui a rebâti le déclencheur des actionneurs en job périodique Nomad sur le VPS
(`veilleur-unites`, raw_exec godadmin) et l'a prouvé vivant : une unité systemd `--user` jetable mise en échec est
re-injectée au webhook `empire.remediation` et le gardien (commande forcée SSH déjà éprouvée) la remet active, **sans
Hermès**. La métrique `empire_veilleur_canari_ok` est scrutée par Prometheus de la tour.

Cette PR ferme la chaîne de preuve pour le **niveau 5** (la charte : le TRAVAIL, pas la réponse) :

- `slo/veilleur.yaml` : objectif Sloth `veilleur-travail` (service `veilleur`), SLI = part du temps où la sonde de
  travail `canari-veilleur` est verte (lecture `gatus_results_endpoint_success{name=~"canari-veilleur"}`), alertes de
  brûlure de budget page + ticket. Calqué sur `slo/stackstorm.yaml`.
- `roles/gatus_preuves/templates/56-modules.yaml.j2` : sonde au corps `canari-veilleur`, requête Prometheus
  `(max(empire_veilleur_canari_ok) == bool 1) * (time() - max(empire_veilleur_horodatage) < bool 1800)` — verte
  seulement si le canari a bien été guéri ET si la mesure a moins de 1800 s. Vérifiée en direct = 1.
- `roles/verite/defaults/main.yml` : `veilleur` ajouté à `verite_slo`, ce qui génère la sonde `slo-veilleur`
  (preuve de niveau 5 EN SERVICE pour le module).
- `docs/SLO_MODULES.json` : fiche 590 complète (13 champs, `preuve.travail.sloth = [["veilleur","veilleur-travail"]]`,
  concurrents écartés justifiés), calquée sur les fiches 31 (StackStorm) et 589 (répartiteur).

Le module est l'actionneur (MAPE-K Execute) : qu'une panne à l'exécution se corrige seule, sans le cerveau. Zéro démon
maison de plus — il réutilise le gardien à commande forcée (1717 exécutions réussies) et le webhook de StackStorm ;
le seul manque était le déclencheur, désormais un job périodique Nomad.
