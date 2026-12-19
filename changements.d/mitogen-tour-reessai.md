### Intégration : Mitogen remis en essai sur la tour, gain lisible ([F-12], charte)

- 19/12 03:52Z, etat/resume_gitops_tour.txt : « Mitogen coupé » sur la tour contrôleur depuis le plantage du portable
  (Windows) sous Mitogen, le 18/12 22:49 ET. Cause corrigée depuis (plays du portable en stratégie normale), mais la tour
  n'avait pas de repère de nouvel essai : coupé pour toujours. ansible_pull_tour_mitogen_reessai lève la coupure une fois.
- delais.py écrit la stratégie de chaque passage (passages_cpu.txt) et la publie dans Prometheus :
  empire_gitops_passage_duree_secondes{strategie} et empire_gitops_passage_cpu_par_strategie_secondes{strategie}.
  Gain de Mitogen = 1 - durée sous mitogen_linear / durée sous linear, lu en direct.
