# claude-rc right-size : cœur dédié → part CPU 1800 MHz

FOCUS point 3 (l'eau et le cloud, chaque machine sa juste part). claude-rc réservait un cœur
entier (`cores = 1`, ~3600 MHz) pour un pic réel de ~895 MHz sur 3 jours (moyenne ~395). Sur la
tour saturée en RÉSERVATION (pas en usage), ce cœur dédié était le plus gros gaspillage.

Changement : tâche principale `claude-rc` → `cpu = 1800` (part réservée, deux fois le pic). Le
cœur revient au bassin commun, la tour respire. Le pilote `exec` n'a pas de `cpu_hard_limit`,
donc claude-rc déborde quand le CPU est libre, mais ne réserve que sa part. Mémoire dure (2 Gio,
`memory.max`) inchangée ; le canari garde son cœur dédié.

Ocyan 31/12 « claude-rc prend trop de jus pour rien » ([D-37] : la plus récente remplace le choix
du 19/12 de cœur dédié). Réversible. Test `test_pilote_exec_limites_dures` mis à jour (claude-rc
= part cpu, canari = cœur).
