### Intégration : le play « Jobs Nomad » joue, délai par tâche, config du portable validée

- 18/12 18:40 ET, lu dans Nomad : aucun job prefect-worker. Cause vérifiée : le play « Jobs Nomad » n'a que des tâches,
  et roles_a_jouer.py ne répondait que des noms de rôles ; un job changé dans nomad/jobs donnait une réponse vide, donc
  le play était sauté. Il répond maintenant TACHES_DU_PLAY quand un changement est lu par les tâches propres d'un play :
  ces tâches jouent, aucun rôle n'est rejoué (cas ajoutés à son --tester).
- ansible.cfg : task_timeout = 1200 (réglage officiel d'Ansible). Plus aucune tâche ne peut figer un passage entier.
- Lecture du portable : nomad config validate, pour la cause de l'agent qui sort en code 1 sans journal.
