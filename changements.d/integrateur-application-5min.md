# Intégration : un commit vert n'applique plus que les rôles qu'il touche (cible : moins de 5 min après « valide »)

Ocyan 17/12 21:53Z : « qu'est-ce qui fait que rien ne passe à l'acte? pourquoi sa commit pas. » Mesure (etat/delais.txt,
etat/ansible.log) : de « valide » à appliqué, 650 à 1000 s par commit, 1 seul commit sur 19 sous 5 min. Cause racine :
le passage rapide sautait un play entier quand rien de ce qu'il lit ne changeait, mais le rejouait EN ENTIER dès qu'un
seul de ses rôles changeait (13 rôles dans le play du lot 9b, une tâche de 122 s dans bascule_glm), et le rejouait encore
à chaque passage tant qu'un module de ce play avait échoué (le commit n'était alors jamais noté).

- roles/ansible_pull/files/roles_a_jouer.py remplace passage_utile.sh : il descend au rôle. Un fichier d'un rôle touche ce
  rôle ; une ligne de site.yml touche le rôle qu'elle nomme, ou tout le play si c'est l'en-tête du play ; une variable de
  group_vars/host_vars touche les rôles qui la lisent (chaîne {{ a }} suivie), ou tout le play si le play la lit ; un autre
  chemin touche les rôles qui le nomment (« empire-outils/ » ne nomme plus outils/, un commentaire ne nomme rien).
  taches/, inventory/, ansible.cfg et requirements.yml touchent tout. Un doute = tout le play.
- taches/passage_fin.yml note le commit même si un module est tombé, avec les rôles tombés sur une 2e ligne ; le passage
  suivant ne rejoue que ceux-là (plus ce que le commit touche).
- site.yml : chaque rôle des plays utilisateur porte « when: '<rôle>' not in passage_saute ». Le passage complet et la
  réconciliation root ne définissent pas passage_saute : ils jouent tout, comme avant.
- Rejoué sur les 25 derniers commits de main : le play du lot 9b passe de 13 rôles à 0 ou 1, le premier play du VPS de
  11 rôles à 0 ou 1.

Pièce maison (règle F-05) : roles_a_jouer.py remplace passage_utile.sh et son essai (retirés dans ce commit, successeur
en place). Raison : aucun module officiel d'ansible-pull ne trie par rôle ; --only-if-changed travaille sur tout le dépôt.
Essai en CI : python3 roles/ansible_pull/files/roles_a_jouer.py --tester (15 cas).

Refs #21
