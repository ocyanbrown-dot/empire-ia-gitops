### Intégration : masque par gitleaks bridé sous le plafond du VPS, passage complet par tranches

- 18/12 15:45 à 16:18 ET : la 1re passe complète, d'un seul tenant à 25 % d'un cœur, n'a pas fini en 30 min et a poussé
  le VPS de 26 à 37 % (etat/eau.txt), au-dessus du plafond de 30 % d'Ocyan (18/12 19:23Z).
- Maintenant : 10 % d'un cœur au plus (5 % du VPS), 4 min de lecture par passage, un passage toutes les 15 min (:07,
  :22, :37, :52, à l'écart de l'ancien masque) ; le passage complet du jour avance par tranches (« reste » dans
  etat.json, compté dans etat/masque_gitleaks.txt) ; gitleaks lit un lot de fichiers par appel (liens dans un dossier
  temporaire, --follow-symlinks) au lieu d'un appel par fichier modifié.
- Tests : tests/test_masque_gitleaks.py (par tranches, plafond de l'unité).
