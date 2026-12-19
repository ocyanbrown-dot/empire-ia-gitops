# Carte des fonctionnalités : BERTopic

Règle [R-17] (Ocyan 18/12 21:37Z) : « Il suffit d'être assez proche des modules qu'on a déjà, puis de savoir exactement
toutes les fonctionnalités que les modules qu'on a déjà font vraiment. » Avant de chercher un nouveau module ou de
déclarer un trou, on cherche ici si un module qu'on a déjà fait le travail.

- Module : BERTopic, dépôt MaartenGr/BERTopic, ligne du registre 584 (nouvelle)
- Version figée : 0.17.4 (03/12/2025, dernière stable sur PyPI au 19/12/2026 ; une bêta 1.0.0b1 existe depuis le
  01/11/2026, non retenue tant qu'elle est bêta) ; à figer dans le rôle qui l'installera. Rien ne l'installe encore,
  donc tout est À ACTIVER sauf SANS OBJET.
- Sources lues : github.com/MaartenGr/BERTopic (README.md, pyproject.toml, docs/changelog.md, bertopic/_bertopic.py,
  bertopic/representation/__init__.py, bertopic/backend/__init__.py, bertopic/backend/_utils.py,
  bertopic/vectorizers/__init__.py, branche master lue par raw.githubusercontent.com) ; PyPI bertopic (JSON, 0.17.4 et
  1.0.0b1) ; documentation maartengr.github.io/BERTopic (pages citées par le README) ; Langfuse Observations API v2
  (langfuse.com/docs/api-and-data-platform/features/observations-api, titre lu).
- Lu le : 19/12/2026, par : session squelette (Claude)

Travail prévu : une tâche Prefect (placée par Nomad) lit les observations de Langfuse (Observations API v2), garde le
texte d'entrée de chaque appel de modèle, le regroupe avec BERTopic sans aucun appel de LLM, et écrit pour chaque groupe
le nombre d'appels, des exemples et les mots qui le décrivent. Un groupe qui revient devient candidat au squelette
(DSPy + GEPA, registre 261) ou au cache (registre 52).

## Fonctionnalités

| fonctionnalité | ce qu'elle fait | réglage (fichier ou clé) | état | raison si OFF ou SANS OBJET | travail maison qu'elle peut remplacer |
|---|---|---|---|---|---|
| ajustement `fit` / `fit_transform` | regroupe une liste de textes en sujets | `BERTopic(...).fit_transform(docs)` | À ACTIVER | | `distiller_appels*` : repérage maison des appels répétés |
| embeddings précalculés | accepte des vecteurs déjà calculés ailleurs | `fit_transform(docs, embeddings=...)` | À ACTIVER | | |
| embeddings sentence-transformers | modèle d'embedding local par défaut (`all-MiniLM-L6-v2`, multilingue si `language="multilingual"`) | `embedding_model` | À ACTIVER | | |
| embeddings Model2Vec | vecteurs statiques très légers, sans torch, sur CPU | `embedding_model` (backend `Model2VecBackend`, paquet `model2vec`) | À ACTIVER | | |
| embeddings FastEmbed | ONNX sur CPU | extra `bertopic[fastembed]` | À ACTIVER | | |
| embeddings scikit-learn (TF-IDF + SVD) | vecteurs sans réseau de neurones ni modèle téléchargé | `embedding_model=make_pipeline(TfidfVectorizer(), TruncatedSVD())` | À ACTIVER | | |
| embeddings par service compatible OpenAI | appelle un point `/embeddings` (le client `openai` accepte un `base_url`) | `OpenAIBackend(client, ...)` | À ACTIVER | candidat : le `nomic-embed-text` déjà servi par honcho-ollama sur la tour (graphiti_tour), si son point `/v1/embeddings` répond | |
| embeddings LangChain | passe par un embedder LangChain | `LangChainBackend` | SANS OBJET | LangChain absent de la pile ; OpenAIBackend ou Model2Vec suffisent | |
| embeddings Cohere | API Cohere | `CohereBackend` | SANS OBJET | service payant hors maison | |
| embeddings Flair, spaCy, Gensim, USE (TensorFlow), pipeline Transformers | autres familles de vecteurs locaux | extras `flair`, `spacy`, `gensim`, `use` | SANS OBJET | doublons plus lourds de sentence-transformers et Model2Vec | |
| embeddings multimodaux (images) | sujets sur images et texte | extra `bertopic[vision]`, `MultiModalBackend` | SANS OBJET | on regroupe des textes d'appels, pas des images | |
| réduction UMAP (défaut) | réduit les vecteurs avant le regroupement | `umap_model` (umap-learn) | À ACTIVER | | |
| réduction PCA, TruncatedSVD, IncrementalPCA, ou aucune | autres réductions de scikit-learn | `umap_model=PCA(...)` ou `BaseDimensionalityReduction()` | À ACTIVER | IncrementalPCA sert au mode en ligne | |
| regroupement HDBSCAN (défaut) | groupes de densité, sujet -1 pour les isolés | `hdbscan_model` | À ACTIVER | | |
| regroupement k-Means, Agglomerative, MiniBatchKMeans | groupes de taille fixée | `hdbscan_model=KMeans(...)` | À ACTIVER | MiniBatchKMeans sert au mode en ligne | |
| cuML (UMAP et HDBSCAN sur GPU) | accélération GPU NVIDIA | `cuml` | SANS OBJET | aucun GPU NVIDIA déclaré dans inventory/, host_vars/, group_vars/ | |
| `CountVectorizer` | mots et n-grammes de chaque sujet, mots vides | `vectorizer_model`, `n_gram_range` | À ACTIVER | | |
| `OnlineCountVectorizer` | vocabulaire qui grandit et oublie (`decay`) | `vectorizer_model=OnlineCountVectorizer(...)` | À ACTIVER | | |
| c-TF-IDF `ClassTfidfTransformer` | poids des mots par sujet ; `bm25_weighting`, `reduce_frequent_words`, `seed_words` | `ctfidf_model` | À ACTIVER | | |
| représentation `KeyBERTInspired` | affine les mots d'un sujet par similarité d'embedding, sans LLM | `representation_model` | À ACTIVER | | |
| représentation `MaximalMarginalRelevance` | mots variés, moins de doublons, sans LLM | `representation_model` | À ACTIVER | | |
| représentation `PartOfSpeech` | garde les mots selon leur nature (spaCy), sans LLM | `representation_model` (extra `spacy`) | À ACTIVER | | |
| représentation `ZeroShotClassification` | étiquette un sujet par un modèle NLI de Transformers (classification, pas génération) | `representation_model` | À ACTIVER | à n'allumer que si les étiquettes candidates sont écrites ; modèle local sur CPU | |
| représentations multiples (multi-aspect) | plusieurs représentations côte à côte | `representation_model={"Main": ..., "Aspect1": ...}` | À ACTIVER | | |
| représentation `OpenAI` | un LLM écrit le nom du sujet | `bertopic.representation.OpenAI` | OFF | le but est zéro appel de LLM (squelette, FOCUS point 2) ; décision : règle d'Ocyan 17/12 13:20 « je veux plus d'appels, c'est du code maintenant » | |
| représentation `LiteLLM` | idem par LiteLLM | `bertopic.representation.LiteLLM` | OFF | même raison | |
| représentation `Cohere` | idem par Cohere | `bertopic.representation.Cohere` | OFF | même raison, et service payant | |
| représentation `LangChain` | idem par une chaîne LangChain | `bertopic.representation.LangChain` | OFF | même raison | |
| représentation `LlamaCPP` | LLM local par llama.cpp | `bertopic.representation.LlamaCPP` | OFF | même raison, et règle « aucun LLM sur le CPU de la tour » | |
| représentation `TextGeneration` | LLM local par Transformers | `bertopic.representation.TextGeneration` | OFF | même raison, et même règle de la tour | |
| représentation `VisualRepresentation` | légende d'images | `representation_model` (extra `vision`) | SANS OBJET | pas d'images | |
| `transform` | range un nouvel appel dans un sujet existant | `.transform([doc])` | À ACTIVER | | |
| en ligne `partial_fit` | apprend par lots sans tout recalculer | `.partial_fit(docs)` avec IncrementalPCA, MiniBatchKMeans, OnlineCountVectorizer | À ACTIVER | | |
| guidé `seed_topic_list` | oriente vers des sujets connus | `BERTopic(seed_topic_list=...)` | À ACTIVER | | |
| zéro-shot `zeroshot_topic_list` | range d'abord dans des sujets nommés d'avance (seuil `zeroshot_min_similarity`, défaut 0.7) | `BERTopic(zeroshot_topic_list=...)` | À ACTIVER | utile pour les familles d'appels déjà connues (TOS, refus, juge) | |
| supervisé, semi-supervisé, manuel | sujets imposés par des étiquettes | `.fit(docs, y=y)` | À ACTIVER | | |
| sujets par classe | répartition des sujets par appelant ou par modèle | `.topics_per_class(docs, classes)` | À ACTIVER | | comptes maison des appels par appelant |
| sujets dans le temps | évolution de chaque sujet par période | `.topics_over_time(docs, timestamps)` | À ACTIVER | | |
| sujets hiérarchiques | arbre des sujets, `get_topic_tree` | `.hierarchical_topics(docs)` | À ACTIVER | | |
| distribution approchée | plusieurs sujets par texte | `.approximate_distribution(docs)` | À ACTIVER | | |
| `calculate_probabilities` | probabilité de chaque sujet par texte (HDBSCAN) | `BERTopic(calculate_probabilities=True)` | À ACTIVER | | |
| `nr_topics`, `reduce_topics` | fusionne jusqu'à N sujets, ou `"auto"` | `nr_topics`, `.reduce_topics(...)` | À ACTIVER | | |
| `reduce_outliers` | range les isolés (stratégies `distributions` (défaut), `probabilities`, `c-tf-idf`, `embeddings`) | `.reduce_outliers(docs, topics, strategy=...)` | À ACTIVER | | |
| `merge_topics`, `delete_topics`, `add_new_topics` | corrige les sujets à la main par code | méthodes | À ACTIVER | | |
| `find_topics` | cherche les sujets proches d'un terme | `.find_topics("...")` | À ACTIVER | | |
| `update_topics` | recalcule les mots sans refaire les groupes | `.update_topics(docs, ...)` | À ACTIVER | | |
| `get_topic_info`, `get_document_info`, `get_representative_docs`, `get_topic_freq` | tableaux des sujets, des textes, des exemples, des comptes | méthodes | À ACTIVER | | rapport maison des appels répétés |
| étiquettes `generate_topic_labels`, `set_topic_labels` | noms de sujets faits de mots, sans LLM | méthodes | À ACTIVER | | |
| fusion de modèles | combine des modèles entraînés à part | `BERTopic.merge_models([...])` | À ACTIVER | | |
| sauvegarde `safetensors`, `pytorch`, `pickle` | garde le modèle entre deux passages | `.save(path, serialization=...)`, `BERTopic.load` | À ACTIVER | choisir `safetensors` | |
| `push_to_hf_hub` | publie le modèle sur Hugging Face | méthode | SANS OBJET | rien ne sort de la maison | |
| `low_memory`, `min_topic_size`, `top_n_words`, `language`, `verbose` | réglages de mémoire, taille minimale d'un sujet, nombre de mots, langue | constructeur | À ACTIVER | | |
| visualisations Plotly | `visualize_topics`, `visualize_documents`, `visualize_hierarchy`, `visualize_hierarchical_documents`, `visualize_heatmap`, `visualize_barchart`, `visualize_term_rank`, `visualize_topics_over_time`, `visualize_topics_per_class`, `visualize_distribution`, `visualize_approximate_distribution` | méthodes (plotly) | À ACTIVER | fichiers HTML écrits par la tâche ; depuis 0.17.4 BERTopic tourne aussi sans plotly | |
| visualisation DataMapPlot | carte statique des textes | `visualize_document_datamap` (extra `datamap`) | À ACTIVER | | |
| installation légère | sans transformers, UMAP ni HDBSCAN (Model2Vec ou inférence seule) | doc tips_and_tricks « lightweight installation » | À ACTIVER | | |

## Travaux maison que ce module peut reprendre

| pièce maison | fonctionnalité qui la remplace | preuve à obtenir |
|---|---|---|
| `distiller_appels*` (PIECES_MAISON.md : « appels répétés transformés en squelette ») pour le repérage des familles d'appels | `fit_transform` + `get_topic_info` sur les entrées des observations Langfuse | fichier d'état daté avec, par groupe, le nombre d'appels sur 7 jours et 3 exemples ; zéro appel de LLM dans la tâche (Langfuse ne montre aucune génération venant d'elle) |
| comptes maison des appels par appelant ou par modèle | `topics_per_class` | même total que l'Observations API v2 sur la même fenêtre |
| suivi maison de la baisse des appels répétés | `topics_over_time` | la courbe d'un groupe passé en squelette tombe à zéro après la bascule |

## Ce que ce module ne fait pas

- Il ne lit pas Langfuse : la tâche Prefect doit tirer les observations (Observations API v2) et lui passer les textes.
- Il ne transforme pas un groupe en code : c'est le travail de DSPy + GEPA (registre 261).
- Il ne sert pas de réponses : le cache est LiteLLM (registre 52).
- Il ne mesure pas l'équivalence d'un remplaçant avec le LLM : c'est DeepEval (registre 531).
- Sans représentation LLM, les noms de sujets sont des listes de mots, pas des phrases.

## Meilleur de sa catégorie (Ocyan 19/12 07:04Z)

« avant d'ajouter quoi que ce soit au registre, il faut s'assurer que ce soit le meilleur de sa catégorie ». Catégorie : regroupement des appels répétés sans LLM. Lu le 19/12/2026 (étoiles : API de recherche GitHub ; versions : PyPI et pages officielles).

| module | étoiles | dernière version | licence | verdict |
|---|---|---|---|---|
| MaartenGr/BERTopic | 8 014 | 0.17.4 (03/12/2025) ; bêta 1.0.0b1 (01/11/2026) | MIT | retenu : regroupe sans aucun LLM (embeddings locaux, HDBSCAN, c-TF-IDF), mode en ligne, comptes par classe et dans le temps, tourne dans une tâche Prefect |
| Langfuse Topics (dans langfuse/langfuse) | 38 815 (dépôt Langfuse) | fonction de Langfuse v4.86.0 et plus ; dernière version du serveur non lue | MIT pour le cœur (GitHub affiche NOASSERTION) | écarté : un modèle de résumé écrit un résumé de chaque trace, puis un modèle de regroupement nomme chaque groupe (doc observability/features/topics) : des appels de LLM pour chaque trace, l'inverse du but |
| jxnl/kura (paquet kura) | 552 | 0.5.4 (09/09/2025) | non indiquée sur GitHub | écarté : un LLM résume chaque conversation avant le regroupement (description du dépôt), et aucune version depuis septembre 2025 |
| PostHog/posthog (Clusters, AI Observability) | 41 633 | non lue | NOASSERTION | écarté : résumé par LLM de chaque élément puis titres écrits par IA (doc llm-analytics/clusters) ; demande PostHog en plus de Langfuse |
