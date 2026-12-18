# Intégration : la tour contrôleur lance enfin ansible-pull (code 127 réparé)

- Cause : l'ExecStart de empire-gitops-tour.service (variante contrôleur) décalait de 4 au lieu de 3 ; /usr/bin/flock
  était retiré et `exec -w 3600 …` sortait en 127 (commande introuvable) chaque minute depuis 02:02 ET le 18/12.
- Correctif : `shift 3`. Essai ajouté : ci/unite_tour_essai.py rend le gabarit et joue chaque ExecStart avec /bin/sh,
  refusé si flock et ansible-pull ne sont pas lancés (l'ancien gabarit sort en 127 dans l'essai).
- docs/RAPPELS.md [R-05] : le VPS bridé par Hostinger (crédits CPU), connu d'Ocyan, à ne pas présenter comme nouveau.
