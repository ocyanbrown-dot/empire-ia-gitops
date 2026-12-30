## 30/12 : charte recalibrée — EN SERVICE en ~1 h, le budget sur 30 jours devient un badge (FOCUS point 4 ; issue #238)

- Ocyan 30/12 : « quand j'avais fait le design en probation en service, c'est censé être 1 heure à partir que le module
  est en fonction ». Problème mesuré live (tour 100.64.0.2:9095) : 22 modules sur 30 en PROBATION (4.5) étaient bloqués
  non par un vrai échec mais par un budget d'erreur sur 30 jours encore négatif, hérité d'échecs d'AVANT leur réparation
  (ancienne preuve 5t = `slo:period_error_budget_remaining:ratio > 0`). Un module réparé pouvait rester 4.5 jusqu'à
  30 jours, le temps que la fenêtre de 30 jours se nettoie seule.
- Correctif (roles/verite/templates/regles_niveaux.yml.j2) : la porte de EN SERVICE (preuve 5t) n'est plus le budget sur
  30 jours mais « le travail respecte son objectif sur chaque fenêtre récente DÉJÀ RINCÉE » — méthode multi-fenêtres du
  SRE workbook de Google. Pour chaque fenêtre W ∈ {1 h, 6 h, 1 j, 3 j} (empire:preuve:fenetre) : exigée seulement une
  fois « rincée » (`min_over_time(4.5t[W]) == 1`, plus aucun échec d'avant la réparation dans W), sinon excusée ;
  excusée aussi si la fenêtre n'est pas lisible (taux ou budget absent). Avec la fenêtre de remontée (stable, 1 h)
  toujours en place, un module sain réparé monte 4.5 → 5 en ~1 h, jamais puni par son passé. JAMAIS affaibli :
  EN SERVICE reste « le travail tient son objectif », vérifié sur plusieurs horizons, pas « healthy / 200 ».
- Le budget sur 30 jours n'est pas perdu : il devient le badge non bloquant `empire:module:eprouve` (ÉPROUVÉ / 5★) et
  le compteur `empire:modules:eprouves`. DÉGRADÉ, ILLISIBLE, et la descente immédiate (ModuleDescend) sont inchangés.
- Barrière promtool renforcée, jamais allégée (outils/tests_prometheus/niveaux.yml) : nouveau cas « excusé-jusqu'au-
  rinçage » (worker en panne 1 h puis réparé → EN SERVICE 1 h après, fenêtres 6 h/1 j/3 j hors objectif mais excusées
  car pas rincées), cas 348 réécrit (budget sur 30 jours brûlé mais travail sain → EN SERVICE, badge éprouve à 0), et
  les assertions du badge. Rendu + `promtool check rules` (2658 règles) + `promtool test rules` : SUCCESS local.
- docs/CHARTE_STATUTS.md mis à jour (niveau 5 et PROBATION). Effet de bord honnête : un module aujourd'hui noté 5 mais
  qui brûle son objectif sur une fenêtre récente déjà rincée redescend à 4.5 — plus juste qu'avant, où un budget sur
  30 jours encore plein pouvait le garder à 5 alors qu'il brûlait en ce moment.
