# Intégration : objectifs au format natif de Sloth, alertes page et ticket allumées

- Oui d'Ocyan 18/12 18:13Z (« toutes les options et toutes les fonctionnalités d'un module doivent toutes être
  activées… j'ai dit oui à tout ») : les 17 fichiers slo/*.yaml passent d'OpenSLO v1alpha au format natif de Sloth
  (prometheus/v1). Chaque objectif porte ses alertes page et ticket multi-fenêtres générées par Sloth ; les alertes
  SloBudgetBruleVite et SloBudgetGlisse écrites à la main sont retirées. La fonction éteinte « alertes page/ticket
  multi-fenêtres » est rallumée.
- slo/openslo.yaml devient slo/sloth-specs.yaml (fiche 355, sonde slo-sloth-specs, série empire:slo_fichiers:total).
- L'objectif de l'eau devient « VPS sous 25 % de CPU 99 % du temps » (ratio brut de temps au-dessus du seuil) : avec
  l'ancien objectif 75 %, l'alerte page de Sloth ne pouvait jamais partir.
- policy/slo/charte.rego vérifie le format natif (version, SloBudget*, page et ticket présents et non éteints,
  objectif qui permet à l'alerte page de partir). La fiche de la charte reste contrôlée par policy/registre.
- CI : sloth v0.16.0 (checksum vérifié) valide et génère les règles, promtool les vérifie et les teste
  (outils/tests_prometheus/sloth_eau.yml : VPS à 90 % = alertes page et ticket, VPS à 10 % = aucune).
- Test : tests/test_sloth_natif.py (rouge sur main, vert ici).
