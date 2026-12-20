## 20/12 01:00Z : session Claude SQUELETTE, module 104 (détection des appels répétés)

FOCUS point 2 (squelette). Issue #632. Lu dans Prometheus de la tour à 00:39Z : module 104 à DÉCIDÉ (1).
appels_repetes.py marchait à la main (rc 0) mais rien ne le lançait.

- roles/production_flux/files/appels_repetes.py : flux Prefect `appels-repetes` (une source illisible le fait échouer).
- roles/production_flux/templates/prefect.yaml.j2 : déploiement `appels-repetes`, file vps (contrainte de données :
  porte.jsonl), toutes les 30 min, une exécution à la fois, pris par le worker du VPS (job Nomad prefect-worker).
- slo/appels-repetes.yaml : objectif Sloth `appels-repetes-rapport` sur l'exporteur officiel de Prefect ; sonde Gatus
  `slo-appels-repetes` (verite_slo).
- docs/SLO_MODULES.json, fiche 104 : preuves nommées jusqu'au travail (canari sans objet, module cadencé).
- tests/test_appels_repetes_prefect.py : rouge sur main, vert sur la tête.
