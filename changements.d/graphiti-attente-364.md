## 24/12 : preuve Graphiti #364 — embedder dédié hors tour + fenêtre d'attente (FOCUS point 6, module 364 vers EN SERVICE)

- Pourquoi : la preuve `graphiti-preuve` tombait « episodes-non-traites » (niveau 364 bloqué). Mesuré en direct : le
  **métier est correct** (les épisodes se traitent, l'invalidation temporelle marche), mais l'embedder nomic tournait sur
  le CPU **saturé de la tour** (load1 ~8-12 sur 4 cœurs, Ollama n'obtenait que ~1,18 cœur) → chaque `add_episode` mettait
  **8 à 13 min** ; avec `SEMAPHORE_LIMIT=1` les deux épisodes passaient en série, au-delà de toute fenêtre raisonnable.
- Correctif principal : **embedder dédié sur portable1** (idle, 2 cœurs libres), nouveau job Nomad
  `nomad/jobs/ollama-embed.nomad.hcl` (ollama/ollama digest figé, `nomic-embed-text`, écoute 100.64.0.4:11434 sur le
  maillage, jamais 0.0.0.0). Graphiti pointe dessus via `graphiti_tour_ollama_url_forcee: http://100.64.0.4:11434`
  (rôle graphiti_tour). **Même modèle 768 dims → les vecteurs déjà enregistrés restent valides.** Prouvé en direct le
  23/12 : embed **~3,8 s à chaud** sur portable1 contre des minutes sur la tour, et la preuve `graphiti-preuve` est
  passée **verte** (faits Alpha/Beta, invalidation temporelle à la bonne date) juste après la bascule.
- Secondaire : `graphiti_tour_preuve_attente_s` et `--attente` du job périodique à **3000 s** — simple marge de sécurité,
  jamais atteinte maintenant que l'embed est rapide. Aucun nouvel essai ajouté (quota GLM préservé), conduite du job
  inchangée.
- Même modèle partout : Graphiti et (à suivre) BERTopic peuvent viser cet embedder ou un jumeau par portable ; aucun
  re-calcul des vecteurs existants.
- Refs #748 (poser les objectifs Sloth des modules frontière ; ici le module 364 Graphiti). Déployé en direct
  (variable Nomad du job graphiti repointée, job ollama-embed soumis, preuve forcée verte) pour garder dépôt == live.
