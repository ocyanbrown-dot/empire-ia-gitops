# Erreurs connues : rôle passage_litellm (BerriAI/litellm, proxy obligé)

Base d'erreurs connues, [R-15]. Écrite le 19/12 06:15Z (issue #49) en changeant le jugement de la preuve du proxy.
Sources : issue #49, etat/gatus_rouges.txt (19/12 00:26 ET), roles/passage_litellm/files/preuve_passage.py.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Preuve rouge sans aucune panne, faute de trafic | la preuve demandait au moins un appel par heure, même quand personne n'appelle de modèle | notre installation | oui : rouge le 19/12 (« aucun appel passé par le proxy ») pendant la pause des sessions Claude | 2 | 4 | 2 | aucune génération dans Langfuse dans l'heure = ILLISIBLE, pas rouge (Ocyan 19/12 00:57 ET, pas d'appel témoin payé) | tests/test_preuve_litellm_trafic.py | issue #49 |
| 2 | Appels de modèle qui contournent le proxy | un appelant parle au fournisseur sans passer par LiteLLM | toutes | oui : à surveiller | 3 | 3 | 3 | générations dans Langfuse sans aucune du proxy = rouge, avec le nombre | tests/test_preuve_litellm_trafic.py | issue #49 |
| 3 | Appelant sans trace Langfuse compté comme « pas de trafic » | seul Langfuse sert de compteur du trafic total | notre installation | possible : un appelant qui ne trace rien n'est pas vu | 2 | 2 | 4 | à poser : compteur du trafic total par la porte (agentgateway) | à écrire | notre installation |
