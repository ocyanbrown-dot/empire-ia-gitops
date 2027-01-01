### agentgateway : part de CPU réglée sur sa mesure (FOCUS point 3)

- 01/01 12:54Z : la passerelle posée par #1047 réserve 600 MHz. Le VPS passe de 505 à 5 MHz libres, et le worker Prefect
  du VPS (100 MHz) sort de la machine. File Prefect `vps` : 4 passages en retard à 13:03Z.
- Aussi en file depuis : la copie VPS de `canari-falco` (100 MHz) et `veilleur-unites` (150 MHz).
- Mesure : pic d'environ 2 MHz sur 7 jours (service systemd, cAdvisor), 1 MHz depuis la pose sous Nomad.
- Part de 600 à 100 MHz. La mémoire ne change pas.
- Contrepartie : la pose redémarre la passerelle, donc une courte coupure de la porte 5798.
- Preuve : tests/test_agentgateway_part_cpu.py, rouge à 600, vert à 100. Retour : remettre 600.
