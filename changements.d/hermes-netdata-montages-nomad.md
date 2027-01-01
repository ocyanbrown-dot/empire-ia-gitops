- FOCUS point 3 (#893, #746) : sur la tour, Netdata ne surveille plus les montages des allocations Nomad
  (`/opt/nomad/data/alloc/*`). Ils portaient 97 % de ses alarmes le 29/12, pour environ 1,1 cœur sur 4. Le rôle netdata
  pose l'exclusion dans `netdata.conf` et relance le service une fois. Retour : retirer le bloc et relancer Netdata.
