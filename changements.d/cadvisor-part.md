- cAdvisor : part Nomad du groupe docker (tour, VPS) portée de 100 à 400 MHz. Cause mesurée le 19/12 17:58Z : cAdvisor
  au plafond et freiné par le noyau (1 553 s et 10 168 s par heure), collecte en délai dépassé (VPS 55 %, tour 0 %).
  FOCUS point 4 (charte : 583 cAdvisor, 357 Prometheus collecte), issue #238.
