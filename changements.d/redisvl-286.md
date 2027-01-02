- Module 286 (RedisVL SemanticCache) EN SERVICE — le cache PAR LE SENS (FOCUS point 2 : le moins d'appels de modèle
  possible). Un Redis à soi (job Nomad `redis-cache`, redis:8 sur la tour, 100.64.0.2:6399, cache éphémère sans volume,
  maxmemory 128mb + éviction LRU) embarque le moteur de recherche RediSearch dont RedisVL a besoin. Une sonde de travail
  (job Nomad raw_exec `canari-redisvl`, toutes les 30 min, roles/verite/files/redisvl_canari.py, venv officiel redisvl)
  range une question connue avec sa réponse dans le `SemanticCache` de RedisVL, puis prouve le métier : la question
  exacte revient du cache (store + index sains), une REFORMULATION serrée est servie la MÊME réponse sous le seuil de
  distance 0.25 (mots différents, même sens → on évite l'appel de modèle = l'argent), et un HORS-SUJET n'est PAS servi
  (pas de fausse réponse). Le vecteur de phrases est nomic-embed-text servi par la porte d'embeddings (module 195,
  100.64.0.1:4001, 768 dims) ; seuil 0.25 mesuré et honnête (redite serrée ~0.05, hors-sujet ~0.43). AUCUN appel de
  modèle, jamais la porte GLM/agentgateway. Battement Gatus `canari-redisvl` VERT seulement si les trois sondes sont
  justes. SLO slo/redisvl.yaml (redisvl-travail) sur la sonde de travail, fiche docs/SLO_MODULES.json 286. redisvl est
  installé dans son venv Python par roles/outils_utilisateur sur la tour (redisvl_ici). Le moteur RedisVL ainsi prouvé
  équipe le système pour couper les appels de modèle répétés par le sens (le cache redis-semantic du proxy LiteLLM,
  module 52, en est un client naturel).
