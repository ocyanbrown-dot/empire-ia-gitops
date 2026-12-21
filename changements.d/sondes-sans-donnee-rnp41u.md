- Sondes Gatus (issue #702, FOCUS point 4 et FOCUS point 6) : une alarme de bris veut dire un bris. Le 21/12, 85 des
  100 sondes rouges n'avaient aucune donnée.
  - Prometheus donne à chaque sonde un état (empire:sonde:etat : verte, temoin, arret_voulu, sans_mesure, brisee) et le
    compte (empire:sondes:par_etat, écrit dans etat/garde_derive.txt). SondeGatusRouge ne part que pour « brisee » ;
    nouvelle alerte SondeSansMesure, même route. Un arrêt voulu cite sa décision datée et tombe seul après un passage
    vert. Un battement muet que rien n'explique reste un bris. Aucune sonde retirée ni rendue verte.
  - Prometheus lit chaque agent Nomad de l'inventaire, donc le chef ; sans lui, la preuve est ILLISIBLE, plus fausse.
  - Sondes slo-* : la fenêtre la plus courte qui a une mesure (slo:sli_error:ratio_derniere_mesure), même série pour
    Backstage, et len(result) > 0 dit à part « aucune mesure ».
  - Canari de Langfuse absent de Prometheus depuis le 20/12 : cause non prouvée ; sa sonde dit maintenant sans_mesure.
  - Tests : tests/test_sondes_trois_etats.py (4 rouges sur main), outils/tests_prometheus/etat_sondes.yml, niveaux.yml.
