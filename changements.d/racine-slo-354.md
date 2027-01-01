# Réconciliation root (module 354) — niveau 5 EN SERVICE : SLO de fraîcheur du passage root — FOCUS point 6

Refs #433.

PR suivante annoncée par #1025 (« PR suivante : SLO Sloth de fraîcheur du passage root (PAGE) qui promeut #354 »).
#1025 a mis fin à la mort silencieuse de 11 jours (19→31/12) de la réconciliation root de la tour (minuterie
maintenue par `Upholds=multi-user.target`, pause par marqueur). Les battements Gatus `racine-vps` et `racine-tour`
(poussés seulement quand le passage root a fini propre, rouges après 75 min) sont verts et stables depuis ~7 h.

Cette PR pose la preuve de **travail** qui manquait (la fiche portait `preuve.travail.a_poser`, ce qui plafonne le
module au niveau 4) :

- `slo/racine.yaml` : objectif Sloth `racine-travail` (service `racine`), SLI = part du temps où les **deux**
  battements `racine-vps` ET `racine-tour` sont verts (`min(gatus_results_endpoint_success{name=~"racine-vps|racine-tour"})`),
  alerte de brûlure **page** + ticket (la fraîcheur root est critique : sa perte = mort silencieuse).
- `roles/verite/defaults/main.yml` : `racine` ajouté à `verite_slo`, ce qui génère la sonde `slo-racine`
  (preuve de niveau 5 EN SERVICE pour le module).
- `docs/SLO_MODULES.json` : fiche 354, `preuve.travail` passe de `a_poser` à
  `sloth=[["racine","racine-travail"]]` et `sonde_slo` passe à `slo-racine`.

Aucune donnée touchée, réversible. La minuterie root et ses battements existent déjà (PR #1025) ; on ne fait que
poser l'objectif Sloth qui lit leur résultat.
