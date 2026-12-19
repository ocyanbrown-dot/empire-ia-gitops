### Pièces maison : vLLM Semantic Router en job Nomad léger, hors du VPS et du client Windows

- FOCUS point 5. Issues #19 et #49. Ocyan 19/12 07:04Z : « occupe-toi du putain de routeur fait maison ».
- nomad/jobs/vllm-sr.nomad.hcl : vLLM Semantic Router v0.5.0 figé par empreinte, jamais sur le VPS (plafond 30 %) ni
  sur le client Nomad Windows du portable (image Linux) ; ExtProc gRPC 50051 derrière agentgateway, aucun listener
  (une seule porte, Langfuse voit chaque appel par LiteLLM) ; modèle de décision Decision-2.0-Kai-0.6B sur le CPU (pas
  vela3-fast, 7 Go) ; seule l'entrée « empire/auto » routée ; refus probable vers glm-5-3-flash-uncensored.
- Rouge puis vert : tests/test_vllm_sr_nomad.py (9 tests ; le fichier du job manque sur main).
- Le routeur maison reste en marche jusqu'à la preuve du remplaçant et au oui d'Ocyan.
