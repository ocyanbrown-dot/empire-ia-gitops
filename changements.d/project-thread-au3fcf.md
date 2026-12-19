- 19/12, FOCUS point 5 (zéro maison, jamais retiré sans suite), issue #49 : pret_7h.py et diag_chaine.py retirés du rôle
  bascule_glm (bilan et relevé du jeudi 17/12 07:00, travail plus attendu ; ce qui est prêt se lit dans Prometheus,
  les sondes rouges dans Gatus) et leurs copies du VPS enlevées. La config de production d'agentgateway est recopiée,
  secrets masqués, dans etat/agentgateway_config_lue.yaml : étape 1 de sa mise en dépôt (budgets, route empire/auto
  vers vLLM Semantic Router), qui retirera budget_passerelle.py et porte_proxy.py.
