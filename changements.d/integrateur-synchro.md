# Intégration : ansible-pull mesuré « en synchro » avec valide (module 16)

- Avant : le SLO du module 16 demandait un passage réussi toutes les 35 min. Depuis le passage complet aux 6 h (PR 68) et la minuterie rapide qui sort en 75 quand rien n'est neuf, ce SLO devenait rouge par construction, sans panne.
- Après : chaque minute, la minuterie rapide relit la tête de valide sur GitHub ; si le VPS porte ce commit et que le dernier passage est sorti à 0, `empire_gitops_synchro_timestamp_secondes` avance. SLO : 99 % du temps en synchro depuis moins de 6 min (OpenGitOps, principe 4 ; Flux, condition Ready).
- Alertes : GitopsHorsSynchro6min (nouvelle), GitopsAucunPassageReussi7h (remplace 35 min). Fiche 16 mise à jour.
