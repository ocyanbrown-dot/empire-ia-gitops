### Intégration : Nomad distribue tout le travail par défaut ([R-17])

- Règle [R-17] dans docs/RAPPELS.md avec les mots d'Ocyan (18/12 21:42Z, 21:43Z, 21:44Z).
- Rôle nomad : spread, débordement mémoire et préemption imposés à chaque passage par l'API officielle de
  l'ordonnanceur (default_scheduler_config n'est lu qu'au premier démarrage du cluster) ; réservation CPU des clients
  calculée depuis la puissance mesurée par Nomad (cpu.totalcompute) selon les plafonds VPS 30 %, tour 85 %, portable 85 %.
- CI : tout service systemd ou compose posé par un rôle est une exception écrite (ci/regles/hors_nomad_exceptions.txt,
  catégorie et raison) ou dans la liste figée « à migrer » (21 services, elle ne peut que descendre).
- [R-10] mis à jour : les workers Prefect tournent comme jobs Nomad, sans machine imposée (Ocyan 18/12 21:51Z,
  « parfait »). Le test eau_nomad_prefect refuse désormais un worker cloué à une machine, plus un worker dans Nomad.
