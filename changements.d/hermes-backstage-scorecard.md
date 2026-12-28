## 28/12 15:10Z : Hermes (alertes), Backstage sert enfin Scorecard (FOCUS point 6)

- Issue #711 : sondes backstage-canari et backstage-temoin rouges depuis le 22/12. Image 3f1366d construite et servie.
- Deux réglages empêchaient la nouvelle image de démarrer (panne connue 42), corrigés dans le job backstage, sans
  reconstruire l'image. Les sondes n'envoient plus metricIds, limité à 255 caractères (panne connue 43).
- « à définir » reste « missed » : le gabarit du catalogue rend cette valeur vide.
- tests/test_backstage_fiche_13_champs.py : 2 rouges sur main, verts ici.
