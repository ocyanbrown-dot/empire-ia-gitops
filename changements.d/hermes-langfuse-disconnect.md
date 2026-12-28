# Langfuse : une coupure de quelques secondes ne le remplace plus

FOCUS point 3. Refs #796, #793. La tour a manqué un battement de Nomad pendant 3 s (28/12, 16:10:29Z) : Langfuse a été
remplacé sur place et coupé environ 10 min, ce qui a fait échouer `appels-repetes`. Bloc officiel `disconnect` de Nomad
(`lost_after = "10m"`, `replace = false`) dans `nomad/jobs/langfuse.nomad.hcl`. Déjà posé en direct à 16:51Z (version 5 du
job), mise à jour sur place, aucun conteneur redémarré. Effet sur une vraie coupure : pas encore observé.
