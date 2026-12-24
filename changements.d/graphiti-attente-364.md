## 24/12 : preuve Graphiti #364 — fenêtre d'attente 1500 → 3000 s (FOCUS point 6, module 364 vers EN SERVICE)

- Pourquoi : la preuve `graphiti-preuve` tombait « episodes-non-traites » (niveau 364 bloqué à 2). Mesuré en direct : le
  **métier est correct** (les épisodes se traitent, l'invalidation temporelle marche), mais l'embedder nomic tourne sur
  CPU et, sous la charge de la tour (load1 ~12 sur 4 cœurs), chaque `add_episode` met **8 à 13 min** ; avec
  `SEMAPHORE_LIMIT=1` les deux épisodes passent **en série** (~27 min). La fenêtre de 1500 s (25 min) coupait avant la fin
  du 2ᵉ épisode, d'où le rouge alors que rien n'est cassé.
- Quoi : `graphiti_tour_preuve_attente_s` (rôle graphiti_tour) et l'argument `--attente` du job périodique passent à
  **3000 s (50 min)** — large marge sur ~27 min, sans risque de chevauchement (`prohibit_overlap`, cron toutes les 6 h).
  Aucun nouvel essai ajouté : une preuve rouge reste rouge (quota GLM préservé), ligne de conduite du job inchangée.
- Dette signalée (hors périmètre, pas un correctif ici) : la lenteur de l'embedder vient de la **saturation de la tour**
  (Ollama n'obtient que ~1,18 cœur). Le vrai gain de latence pour la mémoire de Hermes passera par le rééquilibrage de la
  ruche (déport de charge hors tour), pas par cette fenêtre.
- Refs #364. Déployé en direct (job re-enregistré, passe forcée) pour garder dépôt == live.
