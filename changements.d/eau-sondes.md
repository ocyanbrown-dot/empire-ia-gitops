## Intégration : l'eau reliée à ses trois sondes (Refs #21)

- Ocyan 18/12 14:00Z : OK pour relier l'eau à ses sondes, pour qu'elle puisse être prouvée EN SERVICE.
- eau_mesure.py pousse une 3e sonde Gatus, eau-swap (aucune machine au swap saturé), déclarée dans 55-eau.yaml.
- docs/SLO_MODULES.json, module 328 (Prefect pull, la répartition « eau ») : santé = toutes les sondes eau-
  (eau-vps-sous-25, eau-ecart, eau-swap), SLO = slo-eau ; seuil et question en direct alignés sur les 3 conditions.
- docs/REGISTRE_MODULES.md ligne 328 : nomme ces sondes.
- CHECK de la preuve d'ansible-pull (Ocyan 18/12 14:00Z) : les données ne sont pas figées. La requête du SLO prend
  max() sur les machines (PR 124) et etat/empire_gitops.prom, passages_cpu.txt sont écrits par le contrôleur de la tour
  (dernier passage 09:01 ET). Ce qui lisait encore le VPS : le texte et l'inventaire osquery des modules 16 et 365.
  Module 16 : osquery regarde la minuterie empire-gitops-tour de la tour ; module 365 (Mitogen) : osquery regarde
  ~/.local/share/empire-mitogen et gitops-tour-mitogen.env de la tour (avant : le venv du VPS, d'où « absent des
  machines mesurées »). slo/ansible-pull.yaml : annotations alignées (requête inchangée).
