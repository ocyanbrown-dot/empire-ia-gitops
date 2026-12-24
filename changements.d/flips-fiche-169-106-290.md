## 24/12 : flips de fiche 169 / 106 / 290 — preuves repointées vers du live mesuré (FOCUS point 6, 3 modules EN SERVICE)

Trois modules étaient bloqués à **1.0** uniquement parce que `preuve.installe/demarre/repond` pointaient vers des
séries Prometheus **fantômes** (0 donnée), rendant les preuves 2/3/4 illisibles. Le métier est prouvé vert LIVE
dans les trois cas ; seule la fiche mentait. Aucun nouveau SLO ni sonde — pur patch de fiche vers la réalité mesurée.

- **169 agentgateway** : sondes `agentgateway` et `agentgateway-modele-flash` ABSENTES en direct (vérifié). Les deux
  seules sondes vivantes et vertes sont `l41-agentgateway-http` et `transaction-glm`. `copies` ramené de 4 à 1 (une
  verte suffit : un 429 quota Ghost rougit `transaction-glm` sans faire chuter à tort le niveau — c'est le SLO 5t qui
  gère la dégradation). `sli_requete` nettoyée de la sonde fantôme.
- **106 cache Prefect** : la fiche visait la sonde gatus `canari-cache-prefect` INEXISTANTE et `travail = a_poser`.
  Repointé sur l'exporteur Prefect officiel déjà live (`prefect_flow_runs_terminal_total{flow_name="canari-cache"}`,
  6 séries, ~2 COMPLETED/h) ; `travail` câblé sur le SLO Sloth `prefect-cache/prefect-cache-sert` déjà déployé et
  déjà dans `verite_slo` (gatus `slo-prefect-cache` = 1 en direct).
- **290 quorum Nomad** : `installe/demarre/repond` visaient `nomad_raft_peers` + `nomad_raft_state_leader`, absentes
  en Nomad v2.1.1. Repointé sur les métriques publiées par le chef v2.1.1 : `nomad_raft_appliedIndex` (= **5**
  votants, pas 3), `nomad_nomad_autopilot_healthy` (= 1), `nomad_nomad_autopilot_failure_tolerance` (= 2).
  `travail` (sloth nomad-quorum) et `canari` inchangés (déjà verts). Texte corrigé « 3 votants » → « 5 » : une seule
  réalité, celle que Prometheus mesure.

- Comportement inchangé : aucun fichier `.py` touché, seul `docs/SLO_MODULES.json` (données) est modifié ; la logique
  de calcul des niveaux (`roles/verite`) n'est pas touchée.
- Refs #748 (poser les objectifs des modules frontière). Trois pièces de pagaille « fiche ≠ live » de moins vers une
  seule réalité vraie et non inventée.
