## 2027-01-01 : Vigie des orphelins — détecter un service vivant sans consommateur (FOCUS point 6)

Nouveau module 600 : job Nomad `system` `vigie-orphelins` (chaque machine Linux) qui lit `/proc/net/tcp(6)`
toutes les 60 s et mesure, par port en écoute, le nombre de connexions TCP établies (ses consommateurs).
Un service vivant à 0 consommateur est exposé comme orphelin candidat (`empire_vigie_orphelins_instant`),
sans jamais être arrêté — on mesure, on ne met pas de mur. Modèle fondé sur les connexions réelles, pas sur
`nomadService` (seuls 2 services sur ~37 le lisent). Canari de bout en bout : à chaque passage le job ouvre
une connexion TCP connue sur `127.0.0.1` et vérifie que son analyseur la compte (`empire_vigie_temoin_ok == 1`).

Sortie par le collecteur textfile de node_exporter, lue par le Prometheus de la tour ; SLO `vigie-orphelins-travail`
(objectif 99,0 %, fraîcheur 300 s) sur tour ET VPS. Comble le trou laissé par `capteur_hors_nomad` (#589),
`registre-coherence` (#48) et les sondes-orphelines : aucun ne mesurait les consommateurs d'un service vivant.
Né du tunnel `autossh` trouvé par hasard — plus jamais de module mort par découverte fortuite.

Refs #1055
