## claude-rc (#5) : canari auto-réparation découplé et élargi à 7 j

FOCUS point 6 (tous les modules EN SERVICE).

Le canari 5c de la fiche 5 était un FAUX NÉGATIF structurel : `increase(...restart[26h]) > 0`
**ET** `claude-rc-connecte == 1` — pendant une session active aucune relance n'arrive en 26 h,
donc la série était VIDE (5c=0) alors que l'hôte est connecté. Découplé et élargi : le canari
compte désormais `increase(nomad_client_allocs_restart{...claude-rc...}[7d]) > 0` seul (8 relances
délibérées vues sur 7 j, fenêtre courte = 0). Il prouve que le harnais d'auto-réparation est VIVANT
et agit ; la reconnexion reste prouvée indépendamment par `preuve.repond` (gatus claude-rc-connecte==1,
live) et le travail par `preuve.travail` (SLO Sloth) — exactement le découplage voulu. Le module monte
4.0 → 4.5 (PROBATION) ; il n'atteint PAS 5 (budget SLO 30 j négatif = vraie dette à part). Déploiement
tour chirurgical (re-render registre verite + reload), aucun reconcile complet, aucun sloth generate.
