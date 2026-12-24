### node_exporter : groupe à 600 MHz pour le processeur lent de portable4

- FOCUS point 3 et point 6 (Refs #730). portable4 (Pentium N3540) n'était plus mesuré depuis 05:14Z le 24/12 : 100 MHz
  tenus par cpu_hard_limit y font 5 % d'un cœur, chaque collecte dépassait 10 s. Groupe docker_cpu_lent, 600 MHz ; les
  autres machines gardent 100 MHz. Posé en direct par Hermes le 24/12 à 08:06Z (300) puis 08:18Z (600).
