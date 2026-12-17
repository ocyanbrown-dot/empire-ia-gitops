## 17/12 21:40Z : eau, la tour s'applique elle-même ses rôles, le VPS ne les joue plus qu'en secours (FOCUS point 3)
- Ocyan 17/12 21:12Z : « plus viteeee ». Temps 2 sans attendre le bilan à blanc : le filet est dans le VPS.
- La tour (rôle ansible_pull_tour, mode appliquer) : chaque minute, Git seul compare la branche valide au clone
  (git ls-remote, quelques ms) ; un commit vert est appliqué dans la minute ; rien de nouveau = ansible-pull ne tourne
  pas, sauf passage complet si le dernier bilan a plus de 30 min.
- site.yml : le play « Tour (empire-ia-tour) » ne garde que les 7 rôles locaux. Joué depuis le VPS, il s'arrête pour la
  tour (une seule commande SSH au lieu d'une centaine de tâches) si le dernier passage appliqué de la tour a réussi il y
  a moins de 75 min ; sinon le VPS les rejoue comme avant. Nouveau play « Tour, rôles liés au VPS » : ansible_pull_tour,
  eau_top, verite, restic_sauvegarde, toujours joués depuis le VPS.
- Preuve : etat/resume_gitops_tour.txt (première ligne « (appliquer) … code de sortie 0 ») et la baisse du passage du
  VPS dans etat/eau_cause_vps.txt.

## 17/12 21:45Z : eau, la tour fait son propre passage ansible-pull, à blanc d'abord (FOCUS point 3)
- Constat : le VPS paie tout le travail d'Ansible de la tour (play « Tour », par SSH) : environ 193 tâches par passage
  complet, dont 100 dans des rôles qui ne lisent rien sur le VPS (prefect_worker, prefect_serveur, langfuse_tour,
  production_flux, derive, modules_retires, outils_utilisateur).
- Changement, temps 1 (nouveau rôle ansible_pull_tour, joué depuis le VPS sur la tour) : la tour lance son propre
  ansible-pull de ces rôles, toutes les 30 min, en mode À BLANC (--check --diff, --limit tour, connexion locale), avec
  l'ansible-core et les collections que gitops_racine a déjà posés pour root (aucune deuxième installation). Bilan
  recopié sur le VPS dans etat/resume_gitops_tour.txt. Le VPS ne change rien.
- Restent au VPS : eau_top, verite, restic_sauvegarde, graphiti_tour (ils lisent ou écrivent sur le VPS) et root.
- Temps 2, commit suivant, seulement si le bilan est propre : la tour applique pour de vrai et le VPS saute ces rôles.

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
