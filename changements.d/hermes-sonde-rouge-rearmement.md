- Sondes Gatus (issue #792, FOCUS point 4) : SondeGatusRouge garde l'alerte en feu 15 min quand les mesures de Gatus
  manquent (keep_firing_for, comme SondeSansMesure). Le 29/12 à 21:54:38Z, un redémarrage de Gatus a renvoyé à Hermes,
  comme nouvelles, trois sondes rouges depuis des jours. Contrepartie : une alerte réglée s'éteint 15 min plus tard.
  Aucune sonde retirée ni rendue verte. Test : tests/test_sonde_gatus_rouge_rearmement.py (rouge sur main).
