- Module 286 (RedisVL SemanticCache) — réservation de la sonde `canari-redisvl` taillée au réel (FOCUS point 2 : ne pas
  gaspiller la capacité de la tour). La sonde est entièrement bornée par les entrées/sorties réseau (quelques appels à la
  porte d'embeddings 100.64.0.1:4001 + un store/check dans le Redis à soi 100.64.0.2:6399) : son coût CPU est quasi nul.
  Le `resources { cpu = 500 ; memory = 1024 }` d'origine était un fantôme qui ne tenait plus dans la tour saturée en
  réservation (12062/12240 MHz, ~1 GiB libre) et laissait l'enfant périodique en `pending` (Dimension cpu exhausted).
  On passe à `cpu = 150 ; memory = 512` — assez pour numpy + le client redis + une poignée de vecteurs 768 dims — pour
  que la sonde se place de façon fiable toutes les 30 min et garde son battement Gatus frais. Aucun changement de la
  logique métier ni du seuil de distance : la preuve reste la même (exact servi, reformulation servie sous 0.25,
  hors-sujet rejeté, zéro appel de modèle).
