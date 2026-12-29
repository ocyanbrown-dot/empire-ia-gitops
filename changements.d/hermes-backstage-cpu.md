## 29/12 05:05Z : Backstage remis à 1000 MHz, il dépassait les 10 s de Gatus (FOCUS point 6)

À 300 MHz (#801), le plafond dur freinait environ la moitié de ses périodes CPU. Des lectures du catalogue dépassaient
10 s et brûlaient le budget (SloBudgetBackstageCatalogue). Simulé dans Nomad : placé sur la tour, sans éviction.

Test : tests/test_backstage_part_cpu.py (rouge à 300, vert à 1000). Refs #838.
