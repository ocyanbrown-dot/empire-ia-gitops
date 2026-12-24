## 24/12 : #22 uv — sonde de travail canari-uv-prefect posée, flip 4.0→4.5 (FOCUS point 6)

Module **#22 uv** (charte : modules EN SERVICE, FOCUS point 6). Il était bloqué à 4.0 : sa fondation 2/3/4 est verte
(via la sonde existante `prefect-worker-tour`), mais `preuve.travail` était `a_poser` → aucun objectif Sloth → jamais de 4.5t.

Posé, sans rien maquiller (la version figée est réellement tenue, vérifié en live : `uv tool list` sur la tour donne
`prefect v3.9.8`, égal à `prefect_version: "3.9.8"` de `roles/prefect_worker/defaults/main.yml`) :

- **`nomad/jobs/canari-uv-prefect.nomad.hcl`** : job cadencé (toutes les 30 min, heure de Toronto), contraint sur la tour.
  Tâche `verifie` (raw_exec, utilisateur godadmin) lit `uv tool list` et exige « prefect v3.9.8 » ; tâche `pousse` (docker
  curl) envoie le battement Gatus `modules_uv-prefect-tour` success=true seulement si conforme, via le tunnel
  gatus-vers-tour (127.0.0.1:18090), jeton dans la variable Nomad `nomad/jobs/canari-uv-prefect`.
- **`roles/gatus_preuves/templates/56-modules.yaml.j2`** : nouvel endpoint externe `uv-prefect-tour` (group modules,
  heartbeat 75 min) — fenêtre de la fiche.
- **`taches/canari_uv_prefect_jeton.yml`** + include dans `site.yml` : pose le jeton Gatus du canari dans sa variable Nomad
  (lu sur le VPS `~/.config/empire/gatus.env`, jamais affiché, jamais dans Git).
- **`slo/uv.yaml`** : objectif Sloth `uv-travail` (objectif 99,0 ; alertes page + ticket). SLI = part du temps où la pire de
  `uv-prefect-tour` (version figée tenue) et `prefect-worker-tour` (worker de la tour READY) est verte — les deux volets de
  la mission du module.
- **`roles/verite/defaults/main.yml`** : `uv` ajouté à `verite_slo` (sinon l'objectif est élagué).
- **`docs/SLO_MODULES.json`** (fiche 22) : `preuve.travail` passe de `a_poser` à `{"sloth": [["uv", "uv-travail"]]}`.

Module `cadencé`, `canari: aucun` → la règle 4.5 n'a qu'une partie (4.5t seul). Réversible : retirer l'endpoint du conf.d,
arrêter le job, rendre `preuve.travail` à `a_poser`.
