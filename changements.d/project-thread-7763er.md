## 17/12 21:30Z : session nomad, Nomad mesuré par la charte et vraiment chargé (FOCUS point 6, FOCUS point 3)

Issue #47. Avant : Nomad tournait (serveur tour, clients tour et VPS) mais rien ne mesurait s'il faisait son travail ;
aucune sonde, fiches 42, 115, 116 et 228 à « à définir », 0 politique de mise à l'échelle, aucun service trouvé par
son nom. Son niveau ne pouvait pas être prouvé au-delà de RÉPOND.

- Fiches de la charte : `slo/nomad.yaml` (garde, 95 % des sondes réussies sur les services trouvés par la découverte
  native de Nomad) et `slo/nomad-autoscaler.yaml` (cadencé, 99 % d'évaluations sans erreur), compilées par Sloth ;
  registre 42, 115, 116 et 228 remplis (aucun statut écrit, Conftest vert).
- Vérificateur indépendant (Prometheus de la tour) : métriques des agents Nomad, sondes blackbox de chaque service
  trouvé par `nomad_sd_configs` (aucune adresse écrite à la main), métriques du Nomad Autoscaler trouvées par son nom.
  Gatus : slo-nomad, slo-nomad-autoscaler, canari-nomad, canari-nomad-autoscaler, nomad-agents, nomad-autoscaler-vivant.
- Canari (charte, condition d) : job `canari-nomad` dont la tâche s'arrête seule toutes les 15 minutes ; Nomad doit la
  relancer, la réinscrire sous son nom, et blackbox doit la rejoindre.
- L'eau : job `prefect-worker-commun` (classe calcul, 1 à 4 copies selon le CPU réservé, bloc scaling lu par le Nomad
  Autoscaler) ; plus de places sur la tour pour la file « commun », donc moins de travail commun pour le VPS.
- Ports des tâches sur le maillage (`network_interface = "tailscale0"`), jamais l'adresse publique du VPS.
- Preuve `etat/nomad.txt` à chaque passage : niveau calculé depuis Prometheus au format de la charte, chaque nœud, chaque
  job, chaque service et sa sonde, CPU de chaque machine (maintenant, 1 h, 24 h). CPU du VPS avant ce changement :
  36,2 % (etat/eau.txt, 17/12 16:12 heure de l'Est) ; sa charge vient surtout de services propres au VPS (passages
  d'ansible-pull, connecteur, garde, maillage), que Nomad ne peut pas déplacer.
