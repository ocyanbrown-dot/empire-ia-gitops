## Intégration : l'eau juge enfin le swap (« aucun swap saturé »)

- etat/eau.txt gagne une ligne « Swap : OK / SATURÉ » : un swap plein à 90 % ou plus est saturé (plus de place si la RAM manque). Le critère « aucun swap saturé » de la preuve de l'eau (FOCUS [F-12] point 3) n'était pas jugé.
- Chaque machine montre aussi l'activité de son swap en pages par seconde (node_vmstat_pswpin et pswpout de node_exporter), pour distinguer un swap plein mais immobile d'un swap qui travaille.
- eau.json gagne swap_ok et swap_raison. Les deux sondes Gatus existantes ne changent pas.
