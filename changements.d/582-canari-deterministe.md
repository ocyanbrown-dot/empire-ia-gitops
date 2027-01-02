## 2027-01-01 : canari déterministe du module 582 (alertmanager-to-github) — FOCUS point 4

Le module 582 (alertmanager-to-github) produit son travail (budget 30 j = 1, 0 appel GitHub en échec), mais son
canari 5c — `increase(github_api_requests_total{job="verite-issues",api="issues",status="200"}[1h]) > 0` — ne
passait au vert que lorsqu'un autre module changeait d'état EN SERVICE et faisait ouvrir ou fermer une issue. Aux
heures calmes, aucun appel à l'API issues : le 5c retombait à 0 et le module 582 oscillait 5 <-> 4.5 sans rien de
cassé (illisibilité, pas panne). La mesure était non déterministe, pas le métier.

Ce lot pose le canari que la fiche 582 nommait (« à poser »), sur le patron du témoin de la fiche 55 (battements) :

- `nomad/jobs/canari-verite-issues.nomad.hcl` : job témoin (image officielle python:3.12-slim figée, réseau de
  l'hôte, sur la tour) qui publie sur /metrics la jauge `empire_canari_verite_issues_en_service` = 0 aux minutes
  0-29 UTC, 1 aux minutes 30-59. Aucun appel sortant, aucun jeton.
- fiche 591 (`docs/SLO_MODULES.json`, type garde) : son niveau calculé descend sous EN SERVICE (4) la première
  demi-heure puis remonte à PROBATION EN SERVICE (4.5) la seconde ; `ModuleSousEnService` ouvre alors puis ferme
  l'issue module-591 (PATCH 200 à chaque bout). Deux appels issues-API 200 par heure, au plus ~40 min d'écart : le
  canari du module 582 (`[1h] > 0`) est toujours lisible, sans toucher ni au seuil `> 0` ni à la fenêtre `[1h]`.
- fiche 582 : champ `canari` passé de « à poser… » à la description du témoin posé (la preuve 5c, seuil et fenêtre,
  est inchangée).
- `roles/verite/defaults/main.yml` : sonde Gatus `canari-verite-issues` (groupe verite) qui vérifie le même appel
  200 dans l'heure.

Le témoin plafonne volontairement à 4.5 (son 5c oscille, jamais stable) : il ne prétend jamais EN SERVICE, il bat.
`slo/verite-issues.yaml` (objectif 0.99) n'est pas touché.

Refs #384
