## Intégration : l'eau reliée à ses trois sondes (Refs #21)

- Ocyan 18/12 14:00Z : OK pour relier l'eau à ses sondes, pour qu'elle puisse être prouvée EN SERVICE.
- eau_mesure.py pousse une 3e sonde Gatus, eau-swap (aucune machine au swap saturé), déclarée dans 55-eau.yaml.
- docs/SLO_MODULES.json, module 328 (Prefect pull, la répartition « eau ») : santé = toutes les sondes eau-
  (eau-vps-sous-25, eau-ecart, eau-swap), SLO = slo-eau ; seuil et question en direct alignés sur les 3 conditions.
- docs/REGISTRE_MODULES.md ligne 328 : nomme ces sondes.
