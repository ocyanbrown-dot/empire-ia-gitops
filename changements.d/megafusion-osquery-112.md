## 28/12 08:50Z : session Claude, mégafusion — #112 osquery en PROBATION EN SERVICE (FOCUS point 6)

osquery (#112, découverte sur chaque machine) déjà à 4.5 (PROBATION EN SERVICE) en live ; ce lot met le dépôt au
niveau du live (mesure du point 6 : empire:modules:par_niveau).

- slo/osquery.yaml (neuf) + `osquery` ajouté à `verite_slo` : objectif Sloth `osquery/osquery-travail` sur les deux
  battements osquery déjà verts (preuve-osquery-vps, preuve-osquery-tour) ; budget d'erreur vert en live.
- docs/SLO_MODULES.json, fiche 112 : `preuve.travail` câblée sur `{"sloth":[["osquery","osquery-travail"]]}`, copies
  4→2 (la 4e exigeait « zéro maison » jamais posée et bloquait le niveau à 1), canari `osquery-canari` (vert en live),
  champs requis complétés.
