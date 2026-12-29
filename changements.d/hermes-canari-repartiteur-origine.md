### canari-repartiteur : il prouve de nouveau la route par Nomad

- FOCUS point 4. Dans la nuit du 28 au 29/12 (ET), Nomad a placé ce canari sur l'EliteBook, qui n'envoie aucune commande
  par Nomad : 24 passages, 24 fois la route de secours, et pourtant `empire_repartiteur_canari_ok` = 1. Deux effets : le
  SLO du répartiteur brûlait, et la sonde `repartiteur-route-doree` tombait rouge après une heure sans session. Le canari
  reste sur la machine qui a son job `session-commande`, et il est rouge si la route de secours a servi. Test pytest
  rouge avant, vert après. Refs #779.
