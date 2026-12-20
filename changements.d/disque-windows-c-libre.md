## 20/12 1:00 AM ET : session remote-control-nomad, réserve disque du client Windows sur l'espace libre de C: (FOCUS point 3)

Refs #656, registre 5. Ocyan 20/12 12:55 AM ET : « je dis oui » (sinon Nomad croit que le disque Windows a de la place qu'il n'a pas).

- roles/portable_windows : Nomad mesurait la taille de C: (487 181 Mio) et non son espace libre (122 602 Mio à 12:54 AM ET).
  Il n'alloue plus au plus que 85 % de l'espace libre de C: (Get-PSDrive, relu à chaque passage), comme le client WSL (#659).
