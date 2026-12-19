## 19/12 22:45Z : session charte, probation sur fenêtres courtes et niveau gardé quand une preuve est illisible (FOCUS point 4)

Ocyan 19/12 22:26Z : « oui pour la charte. tant que ça ne brise rien ». Closes #625, refs #614.

- PROBATION EN SERVICE (4.5) se juge sur les fenêtres courtes de Sloth : nouvelle preuve empire:preuve:ok{niveau="4.5t"}
  (mesure lue dans l'heure et aucune alerte page de Sloth en feu, brûlure sur 1 h et 6 h) et preuve 4.5 = 4.5t et canari.
  EN SERVICE (5) garde le budget sur 30 jours (preuve 5, stable sur la fenêtre de remontée).
- ILLISIBLE garde le niveau prouvé (charte, R3) : empire:module:niveau = max(niveau strict, min(niveau souple, niveau du
  cycle d'avant)) ; une collecte ratée ne fait plus tomber un module à DÉCIDÉ ; une preuve lue fausse le fait toujours
  descendre au même cycle. empire:module:illisible nomme la plus basse preuve absente au-dessus du niveau gardé.
- garde_derive.txt.j2 : les noms de niveaux et de preuves se lisent avec .get, un niveau inconnu s'écrit tel quel au lieu
  d'arrêter le premier play ; 4.5t et 4.5 nommés.
- Tests : tests/test_charte_fenetres_courtes.py (rouge sur main), outils/tests_prometheus/niveaux.yml (probation sur
  budget 30 j épuisé, collecte ratée gardée).
