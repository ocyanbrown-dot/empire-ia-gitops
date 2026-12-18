## 18/12 : Intégration : plafonds de CPU de l'eau dans Prometheus et Sloth
- Point du FOCUS servi : [F-18] (Ocyan 18/12 19:23Z : VPS sous 30 %, tour et portable jusqu'à 85 %).
- Rôle verite : règle EauAuDessusDuPlafond (chaque machine contre son plafond, 10 min) à la place de EauEcartTropGrand ;
  EauVpsVaDepasser30 à la place de EauVpsVaDepasser25 ; série machine:cpu_travail:pourcent (node_exporter et
  windows_exporter, hébergeur exclu).
- slo/eau.yaml (Sloth natif) : eau-vps-sous-30, eau-tour-sous-85, eau-portable-sous-85 avec leurs alertes page et ticket.
- Fiche 328 de docs/SLO_MODULES.json mise aux nouveaux plafonds.
- Tests promtool : outils/tests_prometheus/plafonds_eau.yml et sloth_eau.yml (rouges sur main, verts ici).
