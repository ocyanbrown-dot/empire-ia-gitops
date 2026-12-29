## Une seule réalité : alerte de réservation fantôme (complément du right-size) (FOCUS point 3)

Audit « une seule réalité » (ordre du 28/12, point 3) écrit dans etat/une_seule_realite.txt, chaque fait vérifié en
direct. Constat : les chiffres lus par les machines (niveaux, CPU, plafonds, réservations) ont déjà une seule source
(Prometheus) gardée par ~10 tests CI + Conftest ; les réservations suivent déjà le vrai pic (porte-litellm pique à
1857 MHz pour 1000 réservés — sous-réservé, pas à couper ; tour à 72 % de réservation, pas 96 %). Aucune coupe posée.

Seul vrai trou trouvé : l'alerte `TacheNomadAuBoutDeSaPart` ne voit que le sens SOUS-réservé (relever resources.cpu).
Le sens OVER-réservé (réservation fantôme : backstage réservait 1000 MHz, en usait 32) n'avait aucune détection — c'est
lui qui évince du travail au placement (bin-packing), la cause d'#723. Ajout de son complément, une seule source
Prometheus, détection seulement (équivalent libre du Dynamic Application Sizing Enterprise, écarté [R-19]) :

- `tache_nomad:cpu_mhz:pic_2j` : vrai pic sur 2 jours (multi-jours) de chaque tâche.
- `tache_nomad:cpu_mhz:reserve_fantome` : réservation (`:part`) moins ce pic.
- alerte `ReservationCpuFantome` : plus de 600 MHz de fantôme tenu 2 h → baisser resources.cpu (nomad job plan, aucune
  éviction) ; claude-rc (TABOU) et les allocs de commande éphémères écartés ; ticket, jamais une page.

Rendu + `promtool check rules` verts. Aucun niveau ni réservation écrit à la main ([F-26]).

Refs #723
