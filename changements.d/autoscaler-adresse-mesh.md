## Autoscaler : adresse Nomad sur la rue principale du maillage (FOCUS point 3)

Le job `autoscaler` (#228) visait l'API Nomad via `attr.unique.network.ip-address`, qui résout vers l'IP
LAN du nœud (p.ex. `192.168.0.130` sur la tour) — adresse où l'agent Nomad ne tient pas son API. Résultat
mesuré en live : `policy_manager` en `dial tcp 192.168.0.130:4646: connect: connection refused` en boucle
toutes les 10 s, l'autoscaler ne listait aucune politique de scaling et ne réagissait donc jamais à la charge.

Correctif : pointer sur la rue principale du maillage `http://100.64.0.2:4646` (ce que tout l'empire utilise,
joignable de tout nœud de classe calcul). Preuve live après redéploiement : l'autoscaler voit la politique
`canari-autoscaler`, et sous une vraie charge CPU induite dans la tâche témoin il a fait passer le groupe de
1 à 2 copies tout seul (maillage direct, zéro favoritisme d'adresse).
