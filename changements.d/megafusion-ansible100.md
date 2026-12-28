## Module 100 : ansible-core 2.21.7 → PROBATION EN SERVICE, preuve propre découplée d'ansible-pull (FOCUS point 6)

Ocyan (28/12, ordre 9h45) : les fondateurs dans l'ordre de docs/PLAN_MISE_EN_SERVICE.md ; #100 ansible-core
juste après #110 Backstage. Règle de la boucle : « n'enlève jamais un test d'une fiche pour faire monter un
niveau. Si un test manque, tu l'écris. »

La fiche 100 gageait ses preuves installe/démarre/répond sur `gatus_results_endpoint_success{name="racine-vps"}`
(le battement d'ansible-pull) en plus de `ansible-core-version`, en exigeant les deux (copies 2). Or ansible-pull
est **arrêté exprès depuis le 19/12** (#714, ne pas réactiver), donc `racine-vps` est rouge par conception : le
module était condamné à rester à 1 quelle que soit la santé réelle d'ansible-core. De plus la sonde
`ansible-core-version` vivait dans Gatus live mais **n'était pas dans le dépôt** (non codifiée).

Preuve reconstruite, entièrement codifiée et indépendante d'ansible-pull :

- `nomad/jobs/canari-ansible-core.nomad.hcl` (NEUF, périodique sur la tour) : lit la version réelle du venv
  officiel `/opt/empire-ansible/bin`, exige `core 2.21.7`, **et** exécute `ansible localhost -m ping` pour
  prouver que l'exécuteur fonctionne (`"ping": "pong"`). Écrit le relevé textfile node_exporter
  `empire_ansible_core_ok` + `empire_ansible_core_horodatage` (non destructeur, verdict à chaque passage).
- `slo/ansible-core.yaml` (NEUF) : objectif de disponibilité `ansible-core-dispo` (99 %), SLI sur le relevé
  textfile frais (< 75 min), alertes page + ticket.
- `roles/verite/defaults/main.yml` : `ansible-core` déclaré dans `verite_slo` (sinon la règle SLO est élaguée).
- `docs/SLO_MODULES.json` fiche 100 : installe/démarre/répond repointés sur le relevé `empire_ansible_core_ok`
  de la tour (copies 1), `travail` câblé sur le SLO sloth, `canari` marqué sans objet (module cadencé). Les
  champs `sli_requete`/`objectif`/`question_live`/`verificateur`/`sonde_slo` réécrits (plus de « sonde à poser »).

Vérifié en direct sur la tour avant de coder : `empire_ansible_core_ok{machine="tour"}` = 1, frais ;
`slo:sli_error:ratio_rate1h{sloth_service="ansible-core"}` = 0, budget restant = 1, aucune alerte en feu ;
`empire:module:niveau{numero="100"}` = 4.5, illisible 0, dégradé 0, 0 erreur de règle.
