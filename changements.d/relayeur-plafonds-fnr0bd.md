- Relayeur (issue #693, FOCUS point 2) : aucune session relancée sans fin. `--max-turns 30` et aucun sous-agent (leurs
  tours échappent au plafond) ; un module s'arrête après 2 relais de suite sans commit à lui (ligne « Relais: MODULE »
  du message) et reste arrêté jusqu'à ce que sa note change, même après minuit ; état du jour illisible = aucun relais.
  Tests : tests/test_relayeur_nomad.py. Le job reste arrêté sur la tour, sa relance est une étape à part.
