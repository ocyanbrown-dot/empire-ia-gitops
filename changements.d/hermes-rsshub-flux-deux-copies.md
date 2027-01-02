### Sonde rsshub-flux : une seule adresse quand RSSHub a 2 copies (FOCUS point 6)

- 01/01 21:13 EST : la sonde passe rouge pendant l'essai de l'autoscaler (#1118), 2 copies de 21:12:15 à 21:15:00.
- Cause lue dans le gabarit : la boucle nomadService écrit une adresse par copie, sans saut de ligne. Deux copies donnent
  deux adresses collées, donc une adresse invalide.
- Correctif : première copie annoncée seulement. Issue #1122.
- Reste : même ligne dans prefect-worker (flux Horizon), non changée ici, car la pose remplace les workers.
- Preuve : tests/test_rsshub_flux_deux_copies.py, rouge sur main, vert ici. Retour : remettre l'ancienne ligne.
