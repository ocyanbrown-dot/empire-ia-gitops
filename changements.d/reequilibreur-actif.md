## 2027-01-01 : Rééquilibreur ACTIVÉ — il déplace vraiment, il n'observe plus (FOCUS point 6)

Le Rééquilibreur (#972, `nomad/jobs/reequilibreur.nomad.hcl`) tournait depuis ~2 jours en mode OBSERVATION (`REEQ_ACTIF=non`) : il ne faisait que NOMMER dans ses logs l'allocation qu'il déplacerait, sans rien bouger (`empire_reequilibreur_deplacements=0`). L'écart de réservation mesuré entre le nœud le plus chargé et le moins chargé est à ~80 % (`empire_reequilibreur_ecart_pct=80.4`), très au-dessus de son seuil de 25 %.

Passage à `REEQ_ACTIF=oui` : à chaque passage (toutes les 15 min, sur la tour), il re-place pour de vrai UN alloc déplaçable du nœud le plus chargé (`nomad alloc stop` → spread le repose sur le nœud le plus libre). Garde-fous durs inchangés et testés (tests/test_reequilibreur.py) : liste TABOU (claude-rc, agentgateway/GLM, traefik, Hermes, porte-litellm), jamais un job non-service / épinglé dur / à volume / à disque collant / en déploiement / trop jeune (<15 min) ; un seul déplacement par passage ; refroidissement 1 h par job ; le nœud d'accueil doit rester sous 90 % après accueil. Entièrement RÉVERSIBLE (aucune spec modifiée ; retour à `REEQ_ACTIF=non` à tout moment). C'est le geste que spread ne sait pas faire (re-placer un job DÉJÀ en cours) : la tour se vide vraiment vers les portables.

Refs #972
