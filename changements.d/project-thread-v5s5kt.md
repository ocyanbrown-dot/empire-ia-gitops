## 17/12 21:15Z : eau, le passage rapide ne lance plus Ansible chaque minute pour rien (FOCUS point 3)
- Mesure 17/12 15:55 EST (etat/eau_cause_vps.txt, 30 min) : VPS à 67,5 %, empire-gitops-rapide 8,61 %.
- Cause : chaque minute, ansible-pull --only-if-changed démarre Ansible et son module git rien que pour voir que la
  branche valide n'a pas bougé. Mesuré sur une copie du dépôt : 1,2 s de processeur par essai (machine rapide), contre
  moins de 0,01 s pour git ls-remote.
- Changement (rôle ansible_pull, unité empire-gitops-rapide.service) : git compare d'abord le commit de valide sur
  GitHub et celui du clone ; égaux = sortie 75, comme quand le verrou est pris (delais.py n'écrit rien,
  SuccessExitStatus=75 : pas d'unité en échec). Différents, ou GitHub injoignable : ansible-pull tourne comme avant.
- Essayé : branche égale = 75 ; branche en avance = commande lancée ; dépôt injoignable = lancée ; clone absent =
  lancée. systemd-analyze verify sans erreur sur l'unité rendue.

## 17/12 20:40Z : eau, le passage root ne rejoue que les plays root dont un rôle a changé (FOCUS point 3)
- Mesure 17/12 15:15 EST (etat/eau_cause_vps.txt, 30 min) : VPS à 60,6 % de sa capacité, dont 11,7 % de services
  système terminés, surtout empire-gitops-racine (plafond 20 %, 19 à 21 min par commit : eab5fa7 19:33-19:52Z,
  196eecab 19:52-20:13Z).
- Cause : un commit qui touche UN rôle root (falco seul, dans ad991a9) rejouait tous les plays root, à blanc puis pour
  de vrai (aide, osquery, nomad, gitops_racine, modules retirés...).
- Changement (rôle gitops_racine) : Ansible liste les tâches root avec leurs tags (--list-tasks, rien n'est exécuté) ;
  les tags des plays dont aucun rôle n'a changé passent dans --skip-tags, à blanc et à l'application. Un fichier commun
  changé (site.yml, inventaire, variables, ansible.cfg, requirements.yml), une tâche hors rôle ou une tâche sans autre
  tag que root = rien n'est sauté. Le passage complet des 6 h garde sa date dans J/dernier_complet : un passage partiel
  ne la rajeunit pas.
- Essayé sur une copie du dépôt (faux ansible-playbook qui note ses arguments, vraie liste d'Ansible) : bf31e06 vers
  ad991a9 = partiel, garde9b seul joué ; ad991a9 vers 196eecab = rien pour root ; même commit avec un passage complet
  vieux de 7 h = passage complet.
