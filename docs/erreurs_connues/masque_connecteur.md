# Erreurs connues : rôle masque_connecteur

Base d'erreurs connues, [R-15]. Écrite le 30/12 (issue #254) avant de poser un plafond de CPU sur mcp-duet.service.
Sources lues : le rôle et ses tests, les relevés de #254 et #17, cAdvisor (Prometheus de la tour). Les issues amont de
fastmcp n'ont pas été lues : le réglage posé est celui de systemd, pas celui du serveur.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Le VPS dépasse 55 % pendant une demande au connecteur | mcp-duet.service tourne hors Nomad sans limite de CPU : 25 à 30 % du VPS pendant 3 à 4 min ; la demande exacte n'est pas lisible dans cAdvisor | notre installation | oui : 24/12, 30/12 00:23Z, 14:51Z et 15:17Z | 3 | 4 | 2 | CPUQuota de 40 % d'un cœur, en complément de l'unité | tests/test_mcp_duet_plafond_cpu.py | #254 |
| 2 | Une grosse demande au connecteur dépasse le délai du client | le plafond de la ligne 1 allonge les demandes lourdes | notre installation | possible : durée sous plafond pas encore mesurée | 3 | 2 | 2 | valeur dans une seule variable (masque_connecteur_mcp_duet_cpu_quota), à monter si cela arrive | aucun : à lire dans la sonde capacites/mcp-duet | #254 |
| 3 | Le plafond n'agit pas sur le service déjà lancé | le complément est relu sans redémarrage | notre installation | à vérifier après la pose | 2 | 2 | 1 | daemon-reload après la pose | aucun : container_spec_cpu_quota de mcp-duet.service doit valoir 40000 dans Prometheus | #254 |
