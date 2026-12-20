### Gatus : battements (55) et sondes au corps (108) jusqu'à PROBATION EN SERVICE (FOCUS point 6, issue #640)

## 20/12 : session Claude « Gatus en service probation » (FOCUS point 6)

Ocyan 20/12 00:30Z : « Et les dépendances d'un module… ça prend un autre module, il peut s'en occuper ». Gatus (28) et
sa 2e vérification (334) étaient déjà EN SERVICE ; 55 restait à RÉPOND (aucun objectif Sloth) et 108 à DÉCIDÉ (sonde
couverture-sondes-corps « à poser »).

- nomad/jobs/gatus-fonctions.nomad.hcl : job Nomad sur la tour (python:3.12-slim figée par empreinte), script
  roles/verite/files/gatus_fonctions.py posé avec le plan des sondes et le jeton Gatus dans sa variable Nomad
  (taches/gatus_fonctions.yml, play « Jobs Nomad »). Il publie empire_sondes_corps_manquantes (fiches décidées sans
  sonde au corps ni battement, lu dans l'API de Gatus) et pousse le témoin canari-battement-manque une fois sur deux.
- 57-verite.yaml : couverture-sondes-corps, temoin-corps-faux (200 au mauvais corps, rouge voulu), temoin-corps-bon,
  battement témoin canari-battement-manque (10 min) ; canaris canari-battements et canari-sondes-corps.
- slo/battements.yaml et slo/sondes-corps.yaml ; 108 en cliquet (oui d'Ocyan du 20/12 : le compte des fiches sans
  sonde au corps ne remonte jamais et descend jusqu'à 0, porté par la session de chaque module).
- Pannes connues : docs/erreurs_connues/verite.md (lignes G1 à G7).
- Pièce maison inscrite dans ci/regles/pieces_depot.txt (zéro maison, [F-05]) : roles/verite/files/gatus_fonctions.py.
  Pourquoi : ni Gatus (TwiN/gatus) ni Sloth ni Prometheus ne savent dire quelles fiches du registre ont une sonde qui lit
  le corps ; l'API de Gatus rend les conditions, rien ne les compare aux fiches. Remplaçant visé : un contrôle Tech
  Insights de Backstage (fiche 110, déjà EN SERVICE) qui lirait la même API pour chaque entité module-<numéro>, et le
  témoin poussé par l'image officielle curlimages/curl en job périodique ; la pièce est retirée quand ce contrôle sert.
