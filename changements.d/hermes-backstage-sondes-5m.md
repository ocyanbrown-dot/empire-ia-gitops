## 30/12 16:30Z : Hermes (alertes), fausse alerte Backstage à chaque redémarrage (FOCUS point 6)

- Issue #711 : backstage-canari et backstage-temoin lus une fois pendant le redémarrage de Backstage (15:58Z), rouges
  jusqu'à la lecture suivante, 15 min après ; SondeGatusRouge part à 10 min. Backstage répondait déjà.
- Les deux sondes sont lues toutes les 5 min, comme backstage-catalogue. Une vraie panne sonne toujours à 10 min.
- tests/test_backstage_sondes_cadence.py : rouge sur main (15m), vert ici (5m).
