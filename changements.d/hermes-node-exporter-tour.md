### node_exporter de la tour : sa propre part, montages Nomad écartés (Refs #797)

- FOCUS point 6. À 100 MHz et 128 Mo, node_exporter de la tour dépassait 25 s par collecte et a été tué deux fois par
  manque de mémoire le 29/12. Nouveau groupe `docker_tour` : 600 MHz, 256 Mo, `/opt/nomad/data/alloc` écarté du
  collecteur `filesystem`. Posé en direct le 29/12 à 03:23Z (version 8 du job) : collecte à 0,9 s.
- Les montages orphelins de Nomad restent à traiter (root sur la tour, #797).
