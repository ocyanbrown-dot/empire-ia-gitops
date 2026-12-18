# Intégration : eau, le travail CPU quitte le VPS au-dessus de 25 %

- flux_reel.py `choisir()` : une machine au-dessus de son plafond (VPS 25 %) passe après toutes celles sous le leur ; elle ne garde le travail que si aucune autre n'est en ligne, et le dit.
- La charge de chaque machine du pool « eau » est lue dans etat/eau.json (mesure des 2 min, portable Windows compris), node_exporter en secours.
- Test d'abord : tests/test_eau_placement.py (rouge sur main, vert ici).
