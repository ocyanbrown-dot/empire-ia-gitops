### Intégration : anciens workers Prefect arrêtés quand Nomad les remplace ([F-24] étape 2)

- tour-1 et vps-1 (systemd) et EmpireIA-Prefect (portable) sont arrêtés et désactivés, pas supprimés, seulement si Nomad
  montre une allocation prefect-worker en cours sur la même machine ; sinon ils restent lancés.
- docs/erreurs_connues/prefect_worker.md écrit ([R-15]).
