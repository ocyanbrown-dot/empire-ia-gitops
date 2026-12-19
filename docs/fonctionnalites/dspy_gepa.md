# Carte des fonctionnalités : DSPy + GEPA

Règle [R-17] (Ocyan 18/12 21:37Z) : « Il suffit d'être assez proche des modules qu'on a déjà, puis de savoir exactement
toutes les fonctionnalités que les modules qu'on a déjà font vraiment. » Avant de chercher un nouveau module ou de
déclarer un trou, on cherche ici si un module qu'on a déjà fait le travail.

- Module : DSPy (`dspy`, avec `dspy.GEPA` et `dspy.Flex`), dépôt stanfordnlp/dspy, ligne du registre 261 ; GEPA (`gepa`,
  avec `gepa.optimize` et `gepa.optimize_anything`), dépôt gepa-ai/gepa, ligne du registre 288 (complète la 261)
- Version figée : dspy 3.5.1 (PyPI, 18/12/2026 21:57 UTC ; le registre dit encore 3.5.0) et gepa 0.1.4 (PyPI,
  15/07/2026 ; dspy 3.5.1 exige `gepa>=0.1.4,<0.2.0`) ; à figer dans le rôle qui l'installera. Rien ne les installe
  encore, donc tout est À ACTIVER sauf SANS OBJET. Attention : la branche main de gepa a déjà une API
  `optimize_anything` plus récente que 0.1.4 ; on suit 0.1.4 (lue à l'étiquette v0.1.4).
- Sources lues : github.com/stanfordnlp/dspy (pyproject.toml, dspy/teleprompt/__init__.py, dspy/teleprompt/gepa/gepa.py,
  dspy/predict/__init__.py, dspy/adapters/__init__.py, dspy/evaluate/__init__.py, dspy/clients/__init__.py,
  dspy/clients/backend_selection.py, docs/docs/learn/programming/language_models.md, docs/docs/diving-deeper/flex.md,
  branche main) ; notes de version DSPy 3.5.0 (newreleases.io/project/github/stanfordnlp/dspy/release/3.5.0) ;
  github.com/gepa-ai/gepa (README.md et pyproject.toml de main, src/gepa/optimize_anything.py à l'étiquette v0.1.4) ;
  PyPI dspy et gepa (JSON).
- Lu le : 19/12/2026, par : session squelette (Claude)

Travail prévu : pour chaque groupe d'appels répétés trouvé par BERTopic (registre 584), une tâche Prefect prend les
paires entrée et sortie réelles de Langfuse, écrit le groupe comme une signature DSPy, et laisse GEPA réécrire le
programme, jusqu'à du code Python sans appel de modèle quand c'est possible (`dspy.Flex`), ou un programme moins cher.
Le résultat ne bascule qu'après la barrière d'équivalence DeepEval (registre 531).

## Question posée : DSPy 3.5 passe-t-il encore par LiteLLM ?

Non par défaut. Notes de version 3.5.0 : « LiteLLM and OpenAI's Python library are now optional: DSPy calls supported
providers through the lightweight lm15 engine. » Dans pyproject.toml de 3.5.1, `litellm` n'est plus une dépendance,
seulement l'extra `dspy[litellm]`. `engine="auto"` (défaut) prend le moteur natif lm15 et ne passe à LiteLLM que pour
une route non couverte, avant tout appel ; `engine="lm15"` est natif strict ; `engine="litellm"` force LiteLLM. Pour un
point compatible OpenAI, la doc donne : `dspy.LM('openai/<modèle>', api_key='...', api_base='<url>')`, servi en natif.

## Fonctionnalités

| fonctionnalité | ce qu'elle fait | réglage (fichier ou clé) | état | raison si OFF ou SANS OBJET | travail maison qu'elle peut remplacer |
|---|---|---|---|---|---|
| `dspy.LM` vers un point compatible OpenAI | branche DSPy sur un modèle par `api_base` | `dspy.LM('openai/glm-flash', api_base='http://127.0.0.1:4000/v1', api_key=...)` (proxy LiteLLM, alias `glm-flash`, donc cache et traces Langfuse) ou agentgateway 127.0.0.1:5798 | À ACTIVER | GLM flash seulement (règle 16/12 17:57) | appels GLM écrits à la main dans les scripts |
| moteur natif lm15 | appel sans LiteLLM ni SDK OpenAI | `engine="auto"` (défaut) ou `"lm15"` | À ACTIVER | | |
| moteur de compatibilité LiteLLM | routes que lm15 ne couvre pas | `engine="litellm"`, extra `dspy[litellm]` | SANS OBJET | le point compatible OpenAI est couvert en natif ; le proxy LiteLLM du VPS reste devant | |
| `model_type` | `auto` (défaut 3.5), `chat`, `responses`, `text` | `dspy.LM(..., model_type=...)` | À ACTIVER | `responses` seulement si la passerelle le sert | |
| cache DSPy disque et mémoire | un appel identique n'est pas refait | `dspy.configure_cache(enable_disk_cache, enable_memory_cache, disk_cache_dir, disk_size_limit_bytes, memory_max_entries, restrict_pickle)` ; `cache=False` par LM ; `rollout_id` | À ACTIVER | lecture restreinte (`restrict_pickle=True`) par défaut depuis 3.5 | |
| suivi d'usage et historique | jetons, coût, `inspect_history`, `lm.history` | `dspy.configure(track_usage=True)`, `dspy.inspect_history()` | À ACTIVER | | |
| rappels `callbacks` | crochets avant et après chaque module et chaque appel | `dspy.configure(callbacks=[...])` | À ACTIVER | | |
| signatures | décrit entrée et sortie typées d'un appel | `dspy.Signature`, chaînes `"question -> answer"` | À ACTIVER | | consignes écrites à la main dans les scripts |
| `Predict` | un appel selon la signature | `dspy.Predict` | À ACTIVER | | |
| `ChainOfThought` | un appel avec raisonnement | `dspy.ChainOfThought` | À ACTIVER | | |
| `ReAct` (ReActV2 depuis 3.5) | boucle d'outils | `dspy.ReAct`, `dspy.Tool` | À ACTIVER | | |
| `RLM` | modèle récursif qui écrit et lance du code dans un interprète, garde `History` | `dspy.RLM` | À ACTIVER | | |
| `Flex` | module dont le code source est le paramètre à optimiser ; GEPA réécrit son implémentation, y compris « what runs in Python instead of an LM » | `dspy.Flex(signature, interpreter_factory=..., max_predictor_calls=...)` | À ACTIVER | demande un interprète : `PythonInterpreter` (Deno et Pyodide, extra `dspy[deno]`) ou `LocalInterpreter` | `distiller_appels*` : c'est la fonction qui transforme un appel répété en code |
| `BestOfN`, `Refine` | plusieurs essais, garde le meilleur ou corrige | modules | À ACTIVER | | |
| `Parallel`, `MultiChainComparison`, `majority`, `KNN` | lots parallèles, comparaison de chaînes, vote, exemples voisins | modules | À ACTIVER | | |
| adaptateurs `XMLAdapter` (défaut 3.5), `ChatAdapter`, `JSONAdapter` | format des consignes et lecture des sorties | `dspy.configure(adapter=...)` | À ACTIVER | | analyse maison des sorties JSON du modèle |
| `TwoStepAdapter` | 2e modèle pour lire la sortie | adaptateur | OFF | déprécié en 3.5 (notes de version) ; ajoute un appel | |
| types `History`, `Tool`, `ToolCalls`, `Code`, `Reasoning`, `File`, `Image`, `Audio` | champs riches dans les signatures | `dspy.adapters.types` | À ACTIVER | `Image` et `Audio` seulement si un groupe d'appels en porte | |
| `dspy.Evaluate` | note un programme sur un jeu de données, en parallèle | `dspy.Evaluate(devset, metric, num_threads)` | À ACTIVER | | évaluation maison avant bascule |
| métriques sans LLM `EM`, `answer_exact_match`, `answer_passage_match` | égalité normalisée | `dspy.evaluate` | À ACTIVER | | |
| métriques LLM `SemanticF1`, `CompleteAndGrounded` | un modèle juge la réponse | `dspy.evaluate` | À ACTIVER | GLM flash seulement ; DeepEval reste la barrière de bascule | |
| sauvegarde | garde le programme optimisé (état JSON ou programme entier) | `program.save(path)`, `save_program=True`, `dspy.load` | À ACTIVER | | |
| exécution asynchrone et diffusion | `acall`, `dspy.streamify`, `asyncify` | API | À ACTIVER | | |
| `BootstrapFewShot` | ajoute des exemples tirés des bonnes sorties | `dspy.BootstrapFewShot(metric, metric_threshold, ...)` | À ACTIVER | | |
| `LabeledFewShot` | exemples étiquetés tels quels | optimiseur | À ACTIVER | | |
| `BootstrapFewShotWithRandomSearch`, `BootstrapFewShotWithOptuna` | recherche du meilleur jeu d'exemples (Optuna en extra `dspy[optuna]`) | optimiseurs | À ACTIVER | | |
| `KNNFewShot` | exemples choisis par voisinage d'embedding | optimiseur | À ACTIVER | demande un embedder (`dspy.Embedder`) | |
| `MIPROv2` | consignes et exemples optimisés ensemble (`auto="light/medium/heavy"`, `seed`) | `dspy.MIPROv2(metric, auto=...)` | À ACTIVER | | |
| `COPRO` | optimise seulement les consignes | optimiseur | À ACTIVER | | |
| `SIMBA` | règles tirées des lots les plus variables | optimiseur | À ACTIVER | | |
| `InferRules` | déduit des règles écrites des exemples | optimiseur | À ACTIVER | | |
| `Ensemble`, `BetterTogether` | combine des programmes, ou alterne consignes et poids | optimiseurs | À ACTIVER | `BetterTogether` sans sa partie ajustement de poids (voir ligne suivante) | |
| `BootstrapFinetune` | ajuste les poids d'un modèle | optimiseur | SANS OBJET | demande un fournisseur d'ajustement ou un GPU ; aucun LLM local sur la tour | |
| `AvatarOptimizer` | optimise des agents à outils par comparaison | optimiseur | À ACTIVER | | |
| `dspy.GEPA` | réécrit les consignes (et le code des `Flex`) par réflexion d'un LM sur les traces, front de Pareto | `dspy.GEPA(metric, reflection_lm, auto ou max_full_evals ou max_metric_calls)` | À ACTIVER | sorti d'expérimental en 3.5 | `evolution*` (PIECES_MAISON.md, TROU « DSPy + GEPA… pas encore installés ») |
| GEPA : métrique avec retour écrit | la métrique rend score et texte de retour (et `program_trace` en 6e paramètre pour pénaliser chaque appel de LM) | signature de la métrique | À ACTIVER | | |
| GEPA : `reflection_lm` | modèle qui lit les échecs et propose | paramètre | À ACTIVER | GLM flash par le proxy (pas de Claude : quota) | |
| GEPA : `candidate_selection_strategy` | `pareto` (défaut) ou `current_best` | paramètre | À ACTIVER | | |
| GEPA : fusion `use_merge`, `max_merge_invocations` | combine deux candidats du front | paramètres (défaut True, 5) | À ACTIVER | | |
| GEPA : `instruction_proposer`, `code_proposer`, `component_selector` | proposeurs sur mesure ; `round_robin` par défaut | paramètres | À ACTIVER | | |
| GEPA : `reflection_minibatch_size`, `skip_perfect_score`, `add_format_failure_as_feedback`, `failure_score`, `perfect_score`, `num_threads`, `seed` | réglages de la boucle | paramètres | À ACTIVER | | |
| GEPA : `log_dir`, `track_stats`, `track_best_outputs` | journal de la recherche, reprise | paramètres | À ACTIVER | | |
| GEPA : `gepa_kwargs` (`max_reflection_cost`) | plafond de coût de la réflexion | paramètre | À ACTIVER | | garde maison de dépense GLM |
| GEPA : `use_wandb` | suivi dans Weights and Biases | paramètre | SANS OBJET | service hors maison | |
| GEPA : `use_mlflow` | suivi dans MLflow | paramètre | SANS OBJET | aucun MLflow dans la pile ; les traces vont dans Langfuse par le proxy | |
| `gepa.optimize` + `DefaultAdapter` | optimise une consigne système pour une tâche à un tour, sans DSPy | `gepa.optimize(seed_candidate, trainset, valset, task_lm, reflection_lm, max_metric_calls)` | À ACTIVER | `task_lm` et `reflection_lm` en chaîne passent par LiteLLM (extra `gepa[full]`) ; un appelable n'a besoin d'aucun extra | |
| `gepa.optimize_anything` | optimise n'importe quel texte (code, configuration, consigne) contre un évaluateur | `optimize_anything(seed_candidate, evaluator, dataset, valset, objective, background, config=GEPAConfig(...))` | À ACTIVER | | `distiller_appels*` quand la cible est une fonction Python hors DSPy |
| optimize_anything : 3 modes | une tâche (`dataset=None`), plusieurs tâches (`dataset`), généralisation (`dataset` + `valset`) | arguments | À ACTIVER | le mode généralisation colle au besoin : paires Langfuse d'entraînement et de validation | |
| optimize_anything : sans graine | le LM écrit le premier candidat à partir de `objective` | `seed_candidate=None` | À ACTIVER | | |
| optimize_anything : `oa.log` et `capture_stdio` | renvoie au LM des informations de diagnostic (ASI) | `oa.log(...)`, `EngineConfig(capture_stdio=True)` | À ACTIVER | | |
| `EngineConfig` | budget (`max_metric_calls`, `max_candidate_proposals`, `max_reflection_cost`), parallèle (`max_workers`), `cache_evaluation`, `run_dir`, `seed`, `frontier_type`, `acceptance_criterion` | `GEPAConfig(engine=EngineConfig(...))` | À ACTIVER | | |
| `ReflectionConfig` | `reflection_lm` (défaut `openai/gpt-5.1`, à remplacer), `reflection_minibatch_size`, `module_selector`, `reflection_prompt_template`, `custom_candidate_proposer` | `GEPAConfig(reflection=...)` | À ACTIVER | défaut OpenAI payant à remplacer par GLM flash | |
| `MergeConfig`, `RefinerConfig` | fusion de candidats ; affinage par `refiner_lm`, `max_refinements` | `GEPAConfig(...)` | À ACTIVER | | |
| `TrackingConfig` | `logger`, wandb, mlflow | `GEPAConfig(tracking=...)` | SANS OBJET | wandb hors maison, MLflow absent ; `logger` seul suffit | |
| adaptateur DSPy Full Program | fait évoluer un programme DSPy entier (signatures, modules, flot) | `gepa.adapters.dspy_full_program_adapter` | À ACTIVER | | |
| adaptateur Confidence | classification qui pénalise les bonnes réponses au hasard (logprobs) | extra `gepa[confidence]` | À ACTIVER | seulement si GLM rend les logprobs par la passerelle (non vérifié) | |
| adaptateur MCP | optimise descriptions d'outils MCP et consigne système | `gepa.adapters.mcp_adapter` | À ACTIVER | | |
| adaptateur RAG générique | optimise une chaîne de recherche (ChromaDB, Weaviate, Qdrant, Pinecone) | `gepa.adapters.generic_rag_adapter` | SANS OBJET | aucune de ces bases vectorielles dans la pile | |
| adaptateur LangChain | optimise une chaîne LangChain ou LangGraph | extra `gepa[langchain]` | SANS OBJET | LangChain absent de la pile | |
| adaptateurs TerminalBench, AnyMaths | exemples pour Terminus et les maths | `gepa.adapters` | SANS OBJET | hors de nos tâches | |
| compétence d'agent `gepa-optimize-anything` | Claude Code pilote `optimize_anything` | `.claude/skills/gepa-optimize-anything/` du dépôt gepa | À ACTIVER | | |

## Travaux maison que ce module peut reprendre

| pièce maison | fonctionnalité qui la remplace | preuve à obtenir |
|---|---|---|
| `distiller_appels*` (PIECES_MAISON.md : « appels répétés transformés en squelette ») | `dspy.Flex` + `dspy.GEPA` avec métrique qui pénalise chaque appel de LM (`program_trace`), ou `gepa.optimize_anything` sur une fonction Python | pour un groupe : `module_src` final qui ne fait aucun appel de LM, et barrière DeepEval verte sur les paires Langfuse tenues à part |
| `evolution*` (PIECES_MAISON.md : auto-amélioration, TROU) | `dspy.GEPA` sur les jeux de données Langfuse et les verdicts d'Ocyan | score de validation qui monte entre deux passages, écrit dans un fichier d'état daté |
| `*refus*` (PIECES_MAISON.md : apprentissage des refus, remplaçant « Langfuse + DSPy ») | signature DSPy « réponse → refus oui/non » optimisée par `MIPROv2` ou `GEPA` | taux d'accord avec les refus étiquetés dans Langfuse |

## Ce que ce module ne fait pas

- Il ne trouve pas les appels répétés : BERTopic (registre 584) les regroupe d'abord.
- Il ne lit pas Langfuse : la tâche Prefect doit charger les paires (Observations API v2) en `dspy.Example`.
- Il ne décide pas seul de la bascule : la barrière d'équivalence est DeepEval (registre 531) en CI.
- Il ne sert pas de cache de réponses : c'est LiteLLM (registre 52) ; le cache DSPy ne vaut que pour ses propres appels.
- GEPA a besoin d'un LM de réflexion : la recherche coûte des appels GLM, plafonnés par `max_metric_calls` et `max_reflection_cost`.

## Meilleur de sa catégorie (Ocyan 19/12 07:04Z)

« avant d'ajouter quoi que ce soit au registre, il faut s'assurer que ce soit le meilleur de sa catégorie ». Catégorie : compilation d'appels LLM en programme. Lu le 19/12/2026 (étoiles : API de recherche GitHub ; versions : PyPI).

| module | étoiles | dernière version | licence | verdict |
|---|---|---|---|---|
| stanfordnlp/dspy (avec gepa-ai/gepa) | 39 582 (gepa : 7 898) | dspy 3.5.1 (18/12/2026) ; gepa 0.1.4 (15/07/2026) | MIT (les deux) | retenu : seul à réécrire le code du programme (`dspy.Flex`) et pas seulement la consigne ; GEPA est déjà l'algorithme central d'Opik, MLflow et Google ADK (README de gepa) |
| comet-ml/opik (Opik Agent Optimizer, paquet opik-optimizer) | 23 660 | opik-optimizer 3.2.0 ; opik 2.5.7 (18/12/2026) | Apache-2.0 | écarté : enveloppe les mêmes algorithmes (GEPA, MIPRO) autour de la plateforme Opik, qui doublerait Langfuse |
| SylphAI-Inc/AdalFlow | 4 241 | 1.1.4 (01/11/2026) | MIT | écarté : optimise consignes et exemples, pas le code ; communauté 9 fois plus petite |
| zou-group/textgrad | 3 815 | 0.1.8 (26/03/2025) | MIT | écarté : aucune version depuis mars 2025, dernier push juillet 2025 |
