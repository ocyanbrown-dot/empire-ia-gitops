## 24/12 : flips recette complète 24 / 121 / 360 + correctif 290 (FOCUS point 6, modules EN SERVICE)

Trois modules GLM/bascule étaient à **4.0** : vrai travail prouvé vert LIVE, mais sans objectif Sloth
(`preuve.travail = a_poser`) et service absent de `verite_slo` → objectif ÉLAGUÉ, bloqué à 4.0. On câble la
preuve Sloth sur des sondes déjà vivantes et vertes ; aucun service touché (GLM/agentgateway/bascule = tabou).

- **24 glm-flash** → nouveau `slo/glm-flash.yaml` (service `glm-flash`, slo `glm-flash-travail`, SLI sur
  `transaction-glm|garde-glm`, vrai appel GLM flash 1 jeton via la passerelle). `preuve.travail` câblé,
  `preuve.canari` = `transaction-glm`. Live : transaction-glm=1, garde-glm=1.
- **121 garde-glm** → nouveau `slo/garde-glm.yaml` (service `garde-glm`, slo `garde-glm-travail`, SLI sur
  `garde-glm|canari-budget-bascule`, la garde refuse le canari à budget 0 en 429 avant tout appel modèle).
  `preuve.travail` câblé ; `preuve.canari` inchangé (déjà complet). Live : canari-budget-bascule=0.993.
- **360 budget-bascule** → nouveau `slo/budget-bascule.yaml` (service `budget-bascule`, slo
  `budget-bascule-semaine`, SLI = bascule_quota ≤ 60 % de la semaine Ghost). `preuve.travail` + `preuve.canari`
  (canari-budget-bascule) câblés. Live : budget-bascule-semaine=1.
- `glm-flash`, `garde-glm`, `budget-bascule` ajoutés à `verite_slo` (sinon élagués). Les trois sondes
  (transaction-glm, garde-glm, canari-budget-bascule, budget-bascule-semaine) sont déjà posées par les rôles
  hermes/bascule_glm et vertes — **aucune nouvelle sonde**.

- **Correctif 290 (quorum Nomad)** : PR #761 a repointé installe/demarre/repond vers les métriques du chef
  v2.1.1, mais a laissé `copies:3` global s'appliquer à `max(autopilot_healthy)` (=1) et
  `max(autopilot_failure_tolerance)` (=2) → `1>=bool 3` / `2>=bool 3` faux → module coincé à 2.0. Ici
  `copies:1` posé sur demarre et repond (installe garde `count(appliedIndex)=5 >= 3`). Chaîne 2/3/4 verte → 4.5.

- Comportement inchangé : aucun `.py` touché ; `docs/SLO_MODULES.json` (données) + `slo/*.yaml` (objectifs
  déclaratifs) + liste `verite_slo`. La logique de calcul des niveaux n'est pas modifiée.
- Refs #748. Quatre modules de plus vers une seule réalité mesurée, zéro preuve inventée.
