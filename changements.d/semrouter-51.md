- Module 51 (semantic-router) EN SERVICE — tri des demandes par le sens (FOCUS point 1). Un flux Prefect
  `routeur-semantique` (pool eau, file tour, toutes les 15 min, roles/prefect_worker/files/routeur_semantique.py)
  construit un routeur sémantique officiel (aurelio-labs/semantic-router, IndexedRouter, agrégation max) dont l'encodeur
  de phrases est nomic-embed-text servi par la porte d'embeddings (module 195, 100.64.0.1:4001, API OpenAI), classe
  5 phrases canari de route connue (facturation, support technique, compte, livraison), écrit le relevé
  etat/routeur_semantique.json+.txt et pousse la sonde Gatus `canari-routeur-semantique` VERTE seulement si les 5 sont
  sur la bonne route (objectif 100 %). AUCUN appel de LLM (tri par le sens), jamais la porte GLM/agentgateway (module 27).
  Remplace le routeur_semantique.py maison par la bibliothèque officielle. semantic-router est installé avec le worker
  Prefect de la tour (uv tool install --with semantic-router, installation légère sans torch ni sentence-transformers).
  SLO slo/routeur-semantique.yaml (routeur-semantique-travail) sur la sonde de travail, fiche docs/SLO_MODULES.json 51.
