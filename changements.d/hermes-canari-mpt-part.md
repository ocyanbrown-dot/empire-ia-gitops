## 31/12 18:00Z : le canari montage-mpt tient sur la tour, 8 sondes sans canari ont leur groupe (FOCUS points 2 et 6)

- `canari-montage-mpt` réservait 600 MHz. La tour, seule machine permise, en avait 188 à 488 de libres : le passage de
  17:23Z est resté en file et `slo-montage-mpt` a perdu sa mesure. Relevés du canari : 25 MHz au plus. Part ramenée à
  150 MHz, mémoire inchangée.
- Les 8 sondes `slo-*` dont le canari reste à construire (#706) partaient à Hermes comme nouvelles à chaque nouvelle
  sonde sans mesure. Elles ont leur groupe Alertmanager ; elles réveillent encore Hermes, mais plus avec les autres.
- Test : tests/test_canari_mpt_part.py. Refs #706, #724.
