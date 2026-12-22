## 22/12 21:45Z : verite, la collecte node de la tour a 25 s au lieu de 10 (FOCUS point 6)

La tour répond en 6 à 10 s au job `node` de Prometheus, pour un délai par défaut de 10 s : 11 % des collectes échouaient
en 1 h, et chaque trou rallumait GitopsCommitTropLent, GitopsPassageEnEchec et GitopsDernierPassageEnEchec comme
nouvelles. `scrape_timeout: 25s` sur ce job (intervalle 30 s). Posé à la main sur la tour le 22/12 à 21:43:36Z
(ansible-pull arrêté, [D-29]), ce fichier le garde. Test : tests/test_collecte_node_delai.py. Closes #717.
