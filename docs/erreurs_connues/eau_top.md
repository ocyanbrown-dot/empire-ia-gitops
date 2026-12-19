# Erreurs connues : rôle eau_top

Base d'erreurs connues, [R-15]. Écrite le 19/12 04:55Z (issue #21) quand swap_cause.py a été joué aussi sur le VPS, en
lecture seule. Sources lues : roles/atop/files/swap_cause.py, man atop (sortie PRM, champ swap), man proc (VmSwap).

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Historique du swap illisible sans root | journaux /var/log/atop illisibles pour l'utilisateur selon leurs droits | toutes | à lire : le rapport dit « pas de journal atop » ou une série vide si c'est le cas | 2 | 2 | 1 | le rapport garde la lecture de /proc (qui tient le swap maintenant), lisible sans root | tests/test_swap_vps_cause.py | notre installation |
| 2 | Swap vidé par erreur sur le VPS | swap_cause.py sait vider (--appliquer, swapoff) | notre installation | non : sur le VPS, jamais --appliquer (consigne du 19/12 : ne pas vider à la main) | 3 | 1 | 1 | la ligne du VPS n'a pas --appliquer, vérifié par le test | tests/test_swap_vps_cause.py | notre installation |
| 3 | Relevé du disque incomplet sans root | /var/lib/docker et les dossiers de root sont illisibles pour l utilisateur | notre installation | oui : du compte ces dossiers à 0 ; docker system df les lit par le démon | 2 | 3 | 2 | docker system df en plus de du | tests/test_disque_cause.py | notre installation |
