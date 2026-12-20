## 20/12 01:05Z : session modules, numéro 367 en double au registre (FOCUS point 6)

- Ocyan 20/12 00:51Z : « il faut arranger les deux ». Remotion (18/12) et LVM cache (19/12) portaient le 367 ; le
  catalogue de Backstage n'en gardait qu'une entité module-367 (586 pour 587 fiches, panne connue 35 de Backstage).
- Remotion passe au 587 (il n'est cité nulle part ailleurs ; LVM cache garde le 367, cité par le registre, Prometheus et
  les tests), avec sa comparaison du marché de [R-25] (Remotion, Motion Canvas, Revideo, lue sur l'API GitHub).
- tests/test_registre_numeros_uniques.py : rouge sur main (doublon 367), vert ici ; il garde toute la classe (aucun
  numéro donné deux fois). La sonde backstage-catalogue attend alors 587. Closes #634.
