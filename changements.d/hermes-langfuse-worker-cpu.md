## 28/12 : Hermes (alertes), la part CPU de langfuse/worker passe de 150 à 320 MHz (FOCUS point 3)

Refs #730. TacheNomadAuBoutDeSaPart en feu : worker tenait 155 à 263 MHz en moyenne sur 30 min (28/12, 08:19Z à 09:39Z)
pour 150 réservés. Seuil de l alerte à 320 : 288 MHz.

- nomad/jobs/langfuse.nomad.hcl : worker cpu 150 -> 320, déjà posé dans Nomad le 28/12 à 09:39Z (version 4 du job) ;
  sans cette PR, le dépôt le remettrait à 150 à la prochaine pose. Retour : nomad job revert langfuse 3.
