# Carte des fonctionnalités : DeepEval

Règle [R-17] (Ocyan 18/12 21:37Z) : « Il suffit d'être assez proche des modules qu'on a déjà, puis de savoir exactement
toutes les fonctionnalités que les modules qu'on a déjà font vraiment. » Avant de chercher un nouveau module ou de
déclarer un trou, on cherche ici si un module qu'on a déjà fait le travail.

- Module : DeepEval (`deepeval`), dépôt confident-ai/deepeval, ligne du registre 531
- Version figée : 4.3.7 (PyPI, 01/12/2026, dernière publiée au 19/12/2026 ; pyproject.toml de main dit aussi 4.3.7) ;
  à figer dans le rôle qui l'installera. Rien ne l'installe encore, donc tout est À ACTIVER sauf SANS OBJET.
- Sources lues : github.com/confident-ai/deepeval (README.md, pyproject.toml, deepeval/metrics/__init__.py,
  deepeval/metrics/exact_match/exact_match.py, deepeval/metrics/json_correctness/json_correctness.py,
  deepeval/cli/main.py, deepeval/cli/test/command.py, docs/content/docs/data-privacy.mdx, environment-variables.mdx,
  evaluation-eval-modes.mdx, evaluation-local-backend-storage.mdx, (non-llm)/metrics-pattern-match.mdx,
  (agentic)/metrics-tool-correctness.mdx, branche main) ; deepeval.com/docs/metrics-introduction,
  deepeval.com/integrations/models/vllm, deepeval.com/integrations/models/litellm ; PyPI deepeval (JSON).
- Lu le : 19/12/2026, par : session squelette (Claude)

Travail prévu : avant de remplacer un groupe d'appels de LLM par du code (DSPy + GEPA, registre 261), une barrière en
CI rejoue les paires entrée et sortie réelles tirées de Langfuse : chaque entrée passe dans le remplaçant, chaque sortie
est comparée à celle du LLM, et la bascule n'a lieu que si `deepeval test run` sort avec le code 0. Les runners GitHub
n'atteignent pas GLM (bouclage du VPS) : en CI, seules les métriques sans LLM ; les métriques juges tournent dans une
tâche Prefect sur le maillage.

## Fonctionnalités

| fonctionnalité | ce qu'elle fait | réglage (fichier ou clé) | état | raison si OFF ou SANS OBJET | travail maison qu'elle peut remplacer |
|---|---|---|---|---|---|
| greffon pytest et `deepeval test run` | lance les tests d'évaluation comme pytest, code de sortie non nul si un test échoue | `deepeval test run test_*.py` (greffon `pytest11` déclaré dans pyproject) | À ACTIVER | | barrière maison avant bascule d'un appel vers du code |
| `assert_test` | fait échouer le test si une métrique passe sous son seuil | `assert_test(test_case, [metric])` | À ACTIVER | | |
| `evaluate` sans pytest | même évaluation appelée depuis Python (tâche Prefect) | `deepeval.evaluate(test_cases, metrics)` | À ACTIVER | | |
| options de `test run` | `-n` processus, `-c` cache, `-i` ignorer les erreurs, `-r` répéter, `-s` sauter si champ manquant, `-v`, `-d` affichage, `-m` marque pytest, `-id` identifiant, `--exit-on-first-failure`, `--show-warnings` | ligne de commande | À ACTIVER | | |
| cas de test `LLMTestCase` | `input`, `actual_output`, `expected_output`, contexte, `tools_called`, `expected_tools` | `deepeval.test_case` | À ACTIVER | | |
| cas de test `ConversationalTestCase` | plusieurs tours | `deepeval.test_case` | À ACTIVER | seulement pour un groupe d'appels à plusieurs tours | |
| `ExactMatchMetric` | sortie identique à l'attendue après `strip`, sans LLM (« a free, repeatable check with no model call ») | `deepeval.metrics.ExactMatchMetric` | À ACTIVER | | |
| `PatternMatchMetric` | sortie conforme à une expression régulière, sans LLM (`pattern`, `ignore_case`) | `deepeval.metrics.PatternMatchMetric` | À ACTIVER | | contrôles maison par regex |
| `JsonCorrectnessMetric` | sortie valide pour un schéma Pydantic ; le score ne demande aucun LLM, seule l'explication en demande un | `JsonCorrectnessMetric(expected_schema, include_reason=False)` | À ACTIVER | `include_reason=False` pour rester sans LLM | validation maison des JSON |
| métriques sur mesure `BaseMetric` | toute comparaison écrite en code (champ par champ, nombres avec tolérance) dans l'écosystème DeepEval | sous-classe de `BaseMetric` | À ACTIVER | | |
| scores ROUGE et BLEU (`scorer`) | similarité de texte sans LLM | module `deepeval.scorer` (non documenté, doc metrics-introduction) | À ACTIVER | à vérifier dans le code avant usage | |
| `GEval` | un juge LLM note selon un critère écrit (ex. « même sens que la sortie attendue ») | `GEval(criteria, evaluation_params, model=...)` | À ACTIVER | juge GLM flash seulement, hors CI GitHub | comparaison maison « même sens » |
| `DAGMetric`, `ConversationalDAGMetric` | arbre de décision de juges, score déterministe à partir de leurs verdicts | `DeepAcyclicGraph` | À ACTIVER | demande un LLM juge (GLM flash) | |
| `ArenaGEval` | compare deux sorties et choisit la meilleure | `ArenaGEval` | À ACTIVER | utile pour LLM contre remplaçant ; juge GLM flash | |
| `PromptAlignmentMetric`, `HallucinationMetric`, `SummarizationMetric`, `AnswerRelevancyMetric` | juges LLM de suivi des consignes, d'invention, de résumé, de pertinence | `deepeval.metrics` | À ACTIVER | juge GLM flash, seulement si un groupe d'appels en a besoin | |
| métriques RAG (`Faithfulness`, `ContextualRecall`, `ContextualPrecision`, `ContextualRelevancy`, RAGAS, variantes `Turn*`) | qualité d'une chaîne de recherche | `deepeval.metrics` | SANS OBJET | aucune chaîne RAG dans la barrière d'équivalence | |
| métriques d'agent (`TaskCompletion`, `ToolCorrectness`, `ArgumentCorrectness`, `StepEfficiency`, `PlanAdherence`, `PlanQuality`, `ToolUse`, `GoalAccuracy`, `AgentLoopDetection`, `ConversationToolCorrectness`) | qualité d'un agent et de ses outils | `deepeval.metrics` | À ACTIVER | juges LLM (la doc marque `ToolCorrectness` « usesLLMs ») ; seulement pour un groupe d'appels d'outils | |
| métriques de conversation (`KnowledgeRetention`, `ConversationCompleteness`, `TurnRelevancy`, `TurnFaithfulness`, `RoleAdherence`, `TopicAdherence`, `ConversationalGEval`) | qualité d'une conversation | `deepeval.metrics` | À ACTIVER | seulement pour un groupe à plusieurs tours | |
| métriques MCP (`MCPTaskCompletion`, `MCPUse`, `MultiTurnMCPUse`) | usage des serveurs MCP par un agent | `deepeval.metrics` | À ACTIVER | seulement pour un groupe d'appels MCP | |
| métriques de sûreté (`Bias`, `Toxicity`, `PIILeakage`, `NonAdvice`, `Misuse`, `RoleViolation`, `ToolPermission`) | juges LLM de risques de contenu | `deepeval.metrics` | SANS OBJET | la barrière mesure l'équivalence avec la sortie du LLM, pas le contenu | |
| métriques multimodales (`TextToImage`, `ImageEditing`, `ImageCoherence`, `ImageHelpfulness`, `ImageReference`) | qualité d'images | `deepeval.metrics` | SANS OBJET | les groupes visés sont du texte | |
| métriques vocales (une trentaine : `VoiceNaturalness`, `TranscriptionAccuracy`, `AudioGlitch`, `ResponseLatency`…) | qualité d'un agent vocal | `deepeval.metrics` | SANS OBJET | aucun agent vocal | |
| `JevEval`, `ConversationalJevEval`, modes `hybrid` et `system_one` | le modèle Jev de TypeSafe AI décide à la place du LLM | `DEEPEVAL_EVAL_MODE`, `deepeval set-eval-mode` | OFF | demande une clé TypeSafe AI, facturée aux jetons d'entrée (doc evaluation-eval-modes) : SaaS payant, exclu (« no paid SaaS ») | |
| mode d'évaluation `llm` | le juge est un LLM (défaut) | `deepeval set-eval-mode llm` | À ACTIVER | | |
| `AgentJudge` | un agent juge à outils | `deepeval.metrics.AgentJudge` | À ACTIVER | juge GLM flash ; seulement si GEval ne suffit pas | |
| paramètres de métrique `threshold`, `strict_mode`, `async_mode`, `verbose_mode`, `include_reason`, `evaluation_template`, `flaky` | seuil (défaut 0.5, `None` = score seul), score binaire, parallèle, détails, explication, consigne du juge, échec non bloquant | arguments | À ACTIVER | `strict_mode=True` pour la barrière | |
| juge local compatible OpenAI `LocalModel` | branche les métriques juges sur un `base_url` | `LocalModel(model, base_url, api_key, temperature=0)` ou `deepeval set-local-model --model=... --base-url=...` ; `USE_LOCAL_MODEL`, `LOCAL_MODEL_*` | À ACTIVER | `base_url` du proxy LiteLLM (alias `glm-flash`) ou d'agentgateway ; GLM flash seulement | |
| juge `LiteLLMModel` | juge passé par le SDK LiteLLM | `LiteLLMModel(model, api_key, base_url)`, `deepeval set-litellm` | SANS OBJET | `LocalModel` suffit vers le proxy ; évite une 2e copie de LiteLLM | |
| juge sur mesure `DeepEvalBaseLLM` | toute classe qui rend du JSON fiable | sous-classe | SANS OBJET | `LocalModel` couvre le besoin | |
| juges OpenAI, Azure, Anthropic, Gemini, Ollama par la CLI | fournisseurs intégrés | `set-azure-openai`, `set-gemini`, `set-ollama` | SANS OBJET | GLM flash par la passerelle seulement ; Claude réservé à l'abonnement | |
| magasin local des résultats `json` (défaut) ou `sqlite` | garde chaque passage dans `.deepeval/` ou `deepeval.db` | `deepeval set-local-store sqlite`, `DEEPEVAL_LOCAL_STORE`, `DEEPEVAL_RESULTS_FOLDER` | À ACTIVER | `sqlite` pour l'historique | fichiers d'état maison des essais |
| cache des résultats de métriques | ne recalcule pas un cas déjà noté | `deepeval test run -c` (`.deepeval/.deepeval-cache.json`) | À ACTIVER | | |
| `deepeval inspect` | ouvre le dernier passage | CLI | À ACTIVER | | |
| réglages de reprise et de délais | `DEEPEVAL_RETRY_*`, `DEEPEVAL_PER_TASK_TIMEOUT_SECONDS`, `DEEPEVAL_PER_ATTEMPT_TIMEOUT_SECONDS` | variables d'environnement | À ACTIVER | | |
| jeux de données `EvaluationDataset` et `Golden` | lot de cas chargés de CSV ou JSON | `deepeval.dataset` | À ACTIVER | les paires viennent de Langfuse (Observations API v2), exportées en JSON par la tâche Prefect | |
| `push` et `pull` des jeux de données | stocke les jeux dans Confident AI | `dataset.push`, `dataset.pull` | OFF | Confident AI est un SaaS (offres payantes, doc data-privacy) ; les jeux vivent dans Langfuse | |
| `Synthesizer` et `deepeval generate` | fabrique des cas par LLM à partir de documents ou de rien | `deepeval.synthesizer` | OFF | des paires réelles existent dans Langfuse ; fabriquer des cas ajoute des appels de LLM (règle d'Ocyan 17/12 13:20 « je veux plus d'appels ») | |
| simulateur de conversations | joue un utilisateur par LLM (README : conversations synthétiques à plusieurs tours) | module de simulation de deepeval | SANS OBJET | pas de produit conversationnel à tester ici | |
| traçage `@observe` et évaluation par composant | trace les étapes d'une application et les note | `deepeval.tracing` | OFF | le traçage DeepEval envoie vers Confident AI ; les traces vivent déjà dans Langfuse (registre, Langfuse v4 sur la tour) | |
| intégrations de cadres (LangChain, LangGraph, Pydantic AI, CrewAI, LlamaIndex, OpenAI Agents, Google ADK, AI SDK, Mastra, AgentCore) et enveloppes OpenAI et Anthropic | traçage et évaluation dans ces cadres | `deepeval.integrations` | SANS OBJET | aucun de ces cadres dans la barrière | |
| connecteurs vocaux (Vapi, ElevenLabs, LiveKit, Pipecat) | appels simulés vers un agent vocal | `deepeval.integrations` | SANS OBJET | aucun agent vocal | |
| optimiseur de consignes (`deepeval.optimizer` : GEPA, MIPROv2, COPRO, SIMBA) | réécrit les consignes selon les métriques | `deepeval.optimizer` | SANS OBJET | doublon de DSPy + GEPA (registre 261), qui réécrit aussi le code | |
| bancs d'essai (MMLU, HellaSwag, DROP, BIG-Bench Hard, TruthfulQA, HumanEval, GSM8K) | note un modèle sur des tests publics | `deepeval.benchmarks` | SANS OBJET | on ne compare pas des modèles, on compare un remplaçant à des sorties réelles | |
| `deepeval red-team` | attaques automatiques d'un modèle | CLI | SANS OBJET | hors du but de la barrière | |
| Confident AI : `deepeval login`, `logout`, `view`, envoi des passages, tableaux de bord, `set-confident-region`, `CONFIDENT_*` | plateforme en ligne de Confident AI | CLI et `CONFIDENT_API_KEY` | OFF | SaaS payant (« no paid SaaS ») ; sans `login`, rien n'est envoyé (doc local-backend-storage) | |
| `deepeval gate` | contrôle le projet contre une politique de gouvernance | CLI (appelle l'API Confident AI) | OFF | dépend de Confident AI ; la barrière est `deepeval test run` en CI | |
| télémétrie PostHog | envoie noms d'événements, noms de métriques, un UUID et l'IP publique | `DEEPEVAL_TELEMETRY_OPT_OUT=1` | OFF | la doc data-privacy la dit active par défaut ; à couper dans le rôle et en CI (rien ne sort de la maison) | |

## Travaux maison que ce module peut reprendre

| pièce maison | fonctionnalité qui la remplace | preuve à obtenir |
|---|---|---|
| barrière maison avant de passer un appel de LLM en code (squelette, FOCUS point 2) | `deepeval test run` avec `ExactMatchMetric`, `PatternMatchMetric`, `JsonCorrectnessMetric(include_reason=False)` et des `BaseMetric` sur les paires Langfuse | un commit de remplaçant qui casse une paire fait sortir la CI en rouge ; le même avec le bon code sort en vert (preuve rouge puis vert, comme ci/preuve_rouge_vert.py) |
| comparaison maison « même sens » entre deux sorties | `GEval` ou `ArenaGEval` avec `LocalModel` sur GLM flash, dans une tâche Prefect | taux d'accord écrit dans un fichier d'état daté, et appels du juge visibles dans Langfuse avec `X-Porte-Appelant` |
| `juge_*` et `*juge*` (PIECES_MAISON.md, remplaçant prévu : évaluateurs Langfuse) | rien de plus : DeepEval ne prend pas ce rôle, les évaluateurs Langfuse restent le remplaçant décidé | aucune |

## Ce que ce module ne fait pas

- Il ne lit pas Langfuse : la tâche Prefect doit exporter les paires (Observations API v2) en JSON pour `EvaluationDataset`.
- Il ne fabrique pas le remplaçant : c'est DSPy + GEPA (registre 261).
- Il ne regroupe pas les appels répétés : c'est BERTopic (registre 584).
- Il n'atteint pas GLM depuis un runner GitHub : les métriques juges ne tournent qu'à l'intérieur du maillage.
- Ses métriques juges ne sont pas garanties avec un modèle sur mesure : la doc prévient que l'évaluation demande un JSON fiable.

## Meilleur de sa catégorie (Ocyan 19/12 07:04Z)

« avant d'ajouter quoi que ce soit au registre, il faut s'assurer que ce soit le meilleur de sa catégorie ». Catégorie : barrière d'équivalence en CI. Lu le 19/12/2026 (étoiles : API de recherche GitHub ; versions : PyPI et registre npm).

| module | étoiles | dernière version | licence | verdict |
|---|---|---|---|---|
| confident-ai/deepeval | 20 333 | 4.3.7 (01/12/2026) | Apache-2.0 | retenu : greffon pytest natif en Python, comme les tâches Prefect, DSPy et BERTopic ; métriques sans LLM (égalité, regex, schéma JSON) pour la CI et juges branchables sur GLM flash ; tout le SaaS se coupe |
| promptfoo/promptfoo | 28 614 | 0.128.0 sur npm (le paquet PyPI 0.2.0 n'est qu'une enveloppe) | MIT | en réserve : assertions sans LLM et CI solides, mais outil Node et fichiers YAML à part de nos tâches Python ; à reprendre si DeepEval échoue à la preuve |
| Langfuse Experiments (dans langfuse/langfuse, module déjà en place) | 38 815 (dépôt Langfuse) | SDK Python langfuse 5.3.0 (02/12/2026) ; serveur non lu | MIT pour le cœur (GitHub affiche NOASSERTION) | complément, pas remplaçant : garde les jeux de données de paires et les résultats d'expériences (règle [R-17], module qu'on a déjà) ; ne donne pas seul un code de sortie pytest pour bloquer un commit |
