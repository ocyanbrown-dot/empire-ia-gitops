## 28/12 ~14:50Z : mégafusion, self-healing systemd Restart=on-failure (#109) poussé EN SERVICE (FOCUS point 6)

Module 109 (systemd `Restart=on-failure`, l'auto-guérison des services) codifié de 1.0 vers PROBATION EN SERVICE
(4.5), sur une VRAIE reprise après panne prouvée en live. Refs #453. Aucun secret au dépôt ; choix techniques sous
[D-37]/[R-18].

Il plafonnait à 1.0 (illisible=2) : la preuve pointait une sonde Gatus `canari-restart` sans aucune série, et
`preuve.travail` valait `a_poser`. Rien n'était posé. Corrigé par un canari qui PROUVE l'auto-guérison réelle (patron
Trivy #114 / gitleaks #9), pas une liveness :

- `nomad/jobs/canari-restart.nomad.hcl` (NOUVEAU) : job Nomad `system`, épinglé à la tour (contrainte d'attribut
  `node.unique.name == tour` — sonde d'hôte root : pose/tue une unité systemd + écrit le textfile de node_exporter ;
  [F-25] chaque `constraint` porte sa raison `# contrainte :`). Il tient une unité factice `canari-restart.service`
  (`Restart=on-failure`, `StartLimitIntervalSec=0`, posée dans `/run/systemd/system`, tmpfs) et, toutes les 30 min,
  lui injecte une panne (`systemctl kill -s SIGKILL`) puis lit `NRestarts` et `ActiveState` : **vert seulement si
  `NRestarts` a monté de 1 ET l'unité est redevenue active avec un nouveau PID en moins de 60 s**. Écriture
  node_exporter textfile atomique (`mkstemp` + `os.replace`) et NON destructrice : une préemption ou un test non
  terminé ne réécrit rien (garde le dernier bon relevé) ; un échec RÉEL de reprise écrit `ok=0` (signal vrai, pas un
  clobber) → la porte 4.5 ne s'ouvre pas (jamais de faux vert). Empreinte négligeable (cpu 50, mem 48, un `sleep` + un
  `kill` par 30 min).
- `slo/restart.yaml` (NOUVEAU) : SLO Sloth `restart/restart-reprise-60s`. SLI = part des mesures où la reprise a réussi
  (`empire_restart_canari_ok == 1`) ET le relevé est frais (âge < 1,5 h, tolère 2 cycles manqués) ; objectif 99,0 ;
  alertes page + ticket.
- `docs/SLO_MODULES.json` (fiche 109) : `preuve.installe/demarre/repond` recâblés sur `empire_restart_canari_pose`/
  `_actif`/`_horodatage`, `preuve.travail` = `{"sloth":[["restart","restart-reprise-60s"]]}`, `preuve.canari` =
  `empire_restart_canari_ok` vu vert dans l'heure ; `sli_requete`/`verificateur`/`objectif`/`canari`/`depend_de`/
  `sonde_slo` réécrits (ne commencent plus par « sonde à poser »). Sélecteurs exacts, aucun `=~` (règle 9).
- `roles/verite/defaults/main.yml` : `restart` ajouté à `verite_slo` (sinon le SLO est élagué au prochain rendu
  complet du rôle verite).

**Anti-saturation (priorité d'Ocyan)** : job minuscule, épinglé à la tour (16 Go), jamais placé par attribut sur une
petite machine (leçon #736) ; priority 70, prohibit_overlap implicite par le cycle. Pour l'étendre au VPS plus tard,
relâcher vers `${attr.memory.totalbytes} >= 6e9`, jamais par nom.

Live à la codification : `empire:module:niveau{numero="109"}`=4.5, illisible=0, degrade=0,
`slo:sli_error:ratio_rate1h{sloth_service="restart"}`=0, aucune alerte page. Métier prouvé : unité tuée (kill -9)
relancée seule par systemd en **1,585 s** (NRestarts 0→1, active). Dépôt == live.
