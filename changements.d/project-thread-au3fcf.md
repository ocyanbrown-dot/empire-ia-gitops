- 19/12, FOCUS point 5 (zéro maison, jamais retiré sans suite), issue #49 : pret_7h.py et diag_chaine.py retirés du rôle
  bascule_glm (bilan et relevé du jeudi 17/12 07:00, travail plus attendu ; ce qui est prêt se lit dans Prometheus,
  les sondes rouges dans Gatus) et leurs copies du VPS enlevées. La config de production d'agentgateway est recopiée,
  secrets masqués, dans etat/agentgateway_config_lue.yaml : étape 1 de sa mise en dépôt (budgets, route empire/auto
  vers vLLM Semantic Router), qui retirera budget_passerelle.py et porte_proxy.py.
- 19/12, FOCUS point 4 (charte : niveau 5 prouvé sur le vrai travail), demande d'Ocyan 18:04Z : preuves de niveau 5 des
  modules 52 (cache LiteLLM), 329 (cache Prefect) et 169 (agentgateway). Mesures Prometheus officielles du proxy
  (litellm_cache_hits_metric), canari du cache LiteLLM (job Nomad canari-cache-litellm, modèle simulé, aucun quota),
  canari du cache Prefect (flux canari-cache : 2e tâche identique en Cached), objectifs Sloth litellm-cache-sert,
  prefect-cache-sert et agentgateway-appels-glm.
