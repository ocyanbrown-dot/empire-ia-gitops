# Intégration : eau, CPU mesuré sur l'intervalle de 2 min

- eau_mesure.py mesure le CPU et le steal de chaque machine depuis le relevé précédent (60 à 600 s, compteurs gardés dans etat/eau_compteurs.json), comme le rate() de Prometheus ; sans relevé récent, l'échantillon de 5 s reste la mesure.
- Pourquoi : les « pointes » du VPS (54 à 77 %) étaient des rafales de 30 s (porte-sentinelle, canari Prefect) qui tombaient dans l'échantillon de 5 s.
- eau.txt dit sur combien de secondes le CPU est mesuré.
- Test d'abord : tests/test_eau_fenetre.py (rouge sur main, vert ici).
