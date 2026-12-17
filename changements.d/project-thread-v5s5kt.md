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
