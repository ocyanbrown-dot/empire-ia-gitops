### Intégration : une seule source par mesure ([F-26], [R-22])

- Ocyan 19/12 03:06Z « plus de contradiction svp ». etat/eau.txt (eau_mesure.py) et les SLO de Sloth (slo/eau.yaml)
  lisent le CPU de chaque machine dans Prometheus (machine:cpu_travail:pourcent), le même chiffre que la charte ;
  eau_mesure.py ne lit plus les exportateurs. Nouvelle alerte MachineSansMesure quand une machine n'a plus de mesure
  dans Prometheus depuis 10 min. Test source_unique.
