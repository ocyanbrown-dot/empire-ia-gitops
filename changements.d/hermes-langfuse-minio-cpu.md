## 28/12 : Hermes (alertes), la part CPU de langfuse/minio passe de 80 à 160 MHz (FOCUS point 3)

Refs #730. TacheNomadAuBoutDeSaPart en feu : minio tenait 84 MHz en moyenne pour 80 réservés, bridé par cpu_hard_limit
sur 38 % des périodes, pic sur 1 jour à 120 MHz.

- nomad/jobs/langfuse.nomad.hcl : minio cpu 80 -> 160, déjà posé dans Nomad le 28/12 à 08:16Z (version 3 du job) ; le
  dépôt le remettait à 80 à la prochaine pose. Retour : nomad job revert langfuse 2.
