### SondeSansMesure ne se relance plus sur une collecte de Gatus ratée (FOCUS point 2, #706)

- Une collecte de Gatus ratée (24/12 03:17:30Z, 30 s) éteignait l'alerte ; 10 min après, les mêmes 11 sondes revenaient
  à Hermes comme nouvelles. 7 réarmements en 48 h, chacun un appel de modèle pour rien.
- Règle : `keep_firing_for: 15m`, option officielle de Prometheus. Le délai de 10 min avant la première alerte et les
  sondes surveillées ne changent pas. Test : tests/test_sonde_sans_mesure_rearmement.py.
