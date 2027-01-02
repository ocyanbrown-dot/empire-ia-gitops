## 02/01 : Langfuse a le temps de démarrer avant d'être relancé (FOCUS point 6)

Alerte `SondeGatusRouge` sur `reel-appels-repetes`, qui lit Langfuse. `langfuse-web` est rouge depuis 07:40Z.

- Mesuré : les sept tâches de Langfuse redémarrent ensemble à 08:12, 08:18, 08:22 et 08:27Z, soit environ toutes les
  5 min.
- Cause déduite de ce rythme : `check_restart` est au niveau du groupe et relance toute l'allocation après 180 s de grâce
  et 5 échecs. ClickHouse repart alors à froid sur un disque déjà chargé. L'événement Nomad n'a pas été lu.
- `nomad/jobs/langfuse.nomad.hcl` : grace 180 s -> 15 min, healthy_deadline 10 -> 20 min, progress_deadline 15 -> 30 min.
  Ressources, images et données inchangées.
- Une fois la grâce passée, un web bloqué est toujours relancé après 5 échecs.

Test : tests/test_langfuse_demarrage.py. Erreur connue : docs/erreurs_connues/langfuse_nomad.md. Refs #793.
