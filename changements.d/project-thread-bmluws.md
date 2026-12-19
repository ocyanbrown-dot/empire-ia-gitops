### Passage root : un essai partiel sans tâche pour l'hôte n'est plus un échec (FOCUS point 3, #239)

- Ocyan 19/12 18:25Z : « c'est quoi la raison que les choses qui sont prêtes à être appliquées ne s'appliquent pas? ».
  Lu dans etat/portable_wsl_etat.txt : portable_linux « essai à blanc pas propre », rien appliqué à chaque minute depuis
  17:57Z. Le seul rôle root changé (docker_data_root) vise la tour ; l'essai partiel ne jouait aucune tâche pour
  portable_linux, aucun bilan, propre() refusait et dernier_applique n'avançait pas.
- empire-gitops-racine.sh.j2 : aucun_play (aucune tâche, aucune erreur, Ansible lancé) = rien à faire pour root,
  dernier_applique avancé. tests/test_racine_hote_non_vise.py (rouge sur main), garde essai_hote_non_vise, CAPA.
