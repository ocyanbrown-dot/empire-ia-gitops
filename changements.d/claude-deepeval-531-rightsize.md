### Intégration : canari-deepeval taillé au plus juste pour le VPS (module 531)

- Le canari `canari-deepeval` (sonde `deepeval-temoin`) visait le VPS mais ne se plaçait pas : le VPS est réservé à
  ~96 % (2110/2200 MHz), et la tâche `verifie` réservait 200 MHz (+12 pour `pousse`) → placement refusé (« Dimension cpu
  exhausted »). Or c'est un batch de 6 h qui installe deepeval puis joue un test d'une seconde : 200 MHz était très
  surdimensionné. Réservation ramenée à `cpu = 60`, `memory = 768` (l'install pip profite des cycles libres du VPS, dont
  l'usage réel est bien sous la réservation). Total du job = 72 MHz, tient dans les 90 MHz libres avec marge.
- Aucun comportement changé : mêmes tâches, même preuve. Seule la réservation Nomad baisse (le dépôt reste la vérité ;
  pas de divergence posée à la main sur le cluster).
