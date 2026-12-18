# Intégration : un module tombé sur la tour n'arrête plus tout le passage

Avant : le play de Graphiti (un seul hôte, la tour) n'avait pas de rescue. FalkorDB malade faisait tomber le seul hôte du play et Ansible arrêtait tout le playbook : au passage rapide de 19:36 à 19:39 ET le 17/12, le play du passage obligé (VPS) ne s'est jamais joué, donc la clé maîtresse de la PR 82 n'a pas été posée.

Après : Graphiti est dans un block/rescue comme les autres modules, avec le choix des rôles du passage rapide. Le bilan final lit les échecs de chaque hôte (tour comprise) et finit toujours rouge s'il y en a un. Refs #21.
