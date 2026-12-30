# Workers Prefect : une coupure de quelques secondes du chef Nomad ne coupe plus le flux en cours

FOCUS point 3. Refs #796. Le 30/12 à 18:16Z, le chef Nomad (portable1) a perdu le contact 9,8 s. Nomad a déclaré le VPS et la
tour perdus et remplacé leurs workers Prefect : le flux `appels-repetes` de 18:12Z a été coupé, marqué Crashed à 18:21Z, puis
repris et fini à 18:29Z (alerte SloBudgetAppelsRepetesRapport). Bloc officiel `disconnect` de Nomad (`lost_after = "10m"`,
`replace = false`) sur les quatre groupes, comme Langfuse (#833), LiteLLM et Gatus (#855). Déjà posé en direct le 30/12 à
18:36Z (version 13), mise à jour sur place, aucun worker redémarré. Retour : `nomad job revert prefect-worker 12`. Effet sur
une vraie coupure de ces workers : pas encore observé.
