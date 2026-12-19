## 19/12 23:40Z : session modules, Backstage (110) et Tech Insights jusqu'à PROBATION EN SERVICE (FOCUS point 6, fondateur n° 3 de [F-19])

- Lu en direct le 19/12 23:20Z : Backstage, catalogue de logiciels : DÉCIDÉ (1) ; le job backstage plantait au démarrage
  sur l'image officielle 1.55.2 (panne connue 20, « Invalid type in config for key 'backend.listen' ») et la fiche 110
  n'avait ni sonde, ni objectif de Sloth, ni canari nommés.
- nomad/jobs/backstage.nomad.hcl : image construite (backstage/app, Tech Insights 227 et plugin Prometheus 393),
  127.0.0.1:5000/empire-ia/backstage:<commit de backstage/app>@<empreinte> ; empreinte relue au registre AVANT le plan
  (site.yml, NOMAD_VAR_image_empreinte). Entité fiche-canari (fiche sans mission ni description, spec.type canari).
  backend.auth.dangerouslyDisableDefaultAuthPolicy : Gatus lit l'API sans jeton, même exposition que l'invité déjà
  ouvert (maillage privé, un seul utilisateur). Décidé par Ocyan 19/12 23:53Z : « je dis oui ».
- Sondes Gatus (roles/verite/templates/57-verite.yaml.j2) : backstage-pret (RÉPOND), backstage-catalogue (le travail :
  totalItems des composants de type module = nombre de fiches), backstage-canari (entite_description en échec sur
  fiche-canari), backstage-temoin (même contrôle en succès sur module-110).
- slo/backstage.yaml : objectif de Sloth backstage-catalogue (99 %), sonde slo-backstage (verite_slo).
- docs/SLO_MODULES.json, fiche 110 : preuve complète (installe/demarre Nomad backstage, repond backstage-pret, travail
  Sloth, canari deux sondes sur 1 h), champs sans « sonde à poser ».
- backstage-image : HOME et DOCKER_CONFIG de godadmin dans la tâche image (panne connue 31, code 125).
- Ordre du poussage : job backstage sain et compte du catalogue exact d'abord, sondes Gatus ensuite (panne 34).
- tests/test_backstage_en_service.py : 6 rouges sur main, 6 verts ici. Refs #624.
