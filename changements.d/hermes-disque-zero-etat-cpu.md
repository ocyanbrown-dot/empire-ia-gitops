## 23/12 03:40Z : DisquePresquePlein sans fausse alerte à 0 %, tâche etat de claude-rc à 80 MHz (FOCUS point 4)

Le 0 % sans machine venait d'un montage du portable WSL en lecture seule. La règle machine:disque_libre:pourcent écarte la
lecture seule et les partages réseau, et nomme par leur adresse les machines sans étiquette. claude-rc/etat réservait
20 MHz pour un pic mesuré de 71 : 80 MHz. Poser le job claude-rc relance l'hôte Remote Control : à faire quand aucune
session n'est occupée. Test : outils/tests_prometheus/memoire_disque.yml. Refs #730.
