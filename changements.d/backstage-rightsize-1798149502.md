### backstage #110 : CPU right-sizé 1000→300, 700 MHz de réservation rendus à la tour — FOCUS point 3 (chaque machine porte sa juste part)

- Besoin (issues #722/#723, « allège la tour ») : la tour est saturée en RÉSERVATION CPU (≈ 96 %,
  11740/12240 MHz) alors que l'usage réel mesuré des allocs n'est que ~3000 MHz. Nomad refuse donc de placer
  gatus-fonctions, prometheus-mcp et registre-images, évincés en boucle, et les sondes slo-battements (#55) et
  slo-sondes-corps rougissent.
- Mesuré avant : backstage (#110, niveau 4, pas en service) RÉSERVE 1000 MHz sur sa tâche backstage mais n'en
  consomme que ~32 (cAdvisor). Pur fantôme de réservation.
- Fait : `cpu` 1000 → 300 sur la tâche backstage de `nomad/jobs/backstage.nomad.hcl` (≈ 9x de marge sur l'usage
  mesuré). `cpu_hard_limit = true` conservé (plafond dur respecté). Libère 700 MHz de réservation sur la tour.
- Preuve live : déploiement backstage v31 réussi, 1 alloc saine (plafond 300 tenu au démarrage) ; réservation
  tour 11540 → 11040 MHz ; gatus-fonctions / prometheus-mcp / registre-images / verite-blackbox 1 running
  chacun, plus d'éviction en boucle ; #55 battements = 4.5 tenu, #110 inchangé à 4 (pas de régression). Sert
  aussi FOCUS point 6 (garde les modules de supervision EN SERVICE).
- Réversible : remonter la valeur. Mitigation de #722/#723 (ne ferme pas) ; la réservation 2220 MHz de
  StackStorm reste sur la tour, son déclouage est un déplacement d'état séparé (recette migration).
- Comportement inchangé : ce changement ne modifie qu'une valeur de réservation CPU d'un job Nomad existant,
  aucun code ni rôle touché.
