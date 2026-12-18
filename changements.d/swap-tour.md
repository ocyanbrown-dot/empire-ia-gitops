## Intégration : cause du swap plein de la tour, swap vidé une fois (Refs #21)

- Ocyan 18/12 14:03Z : « j'ai dit oui pour vider le swap de la tour » et « C'est quoi qui a causé cette situation-là? ».
- roles/atop : swap_cause.py (colle autour d'atopsar -m et atop -P PRM, outils officiels d'Atoptool/atop) trouve quand
  le swap s'est rempli et quels processus tenaient la mémoire, note qui tient le swap maintenant (/proc), puis vide le
  swap une seule fois (swapoff -a, swapon -a) si la RAM disponible dépasse le swap utilisé de 1,5 Gio. Tour seulement.
- roles/eau_top : la minuterie eau-cause recopie le rapport dans etat/swap_tour.txt du VPS.
- Pièce maison ajoutée à ci/regles/pieces_depot.txt : roles/atop/files/swap_cause.py. Aucun module officiel ne relie
  l'historique d'atop à « quand et par qui le swap s'est rempli » ; c'est de la colle autour d'atopsar et d'atop -P PRM.
  Remplaçante : le panneau mémoire de Netdata (déjà en place) le jour où son historique couvre la période voulue.
