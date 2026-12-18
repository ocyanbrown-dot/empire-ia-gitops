## 18/12 : Intégration : plafonds de CPU de l'eau et modules fondateurs d'abord
- Point du FOCUS servi : [F-03] l'eau, [F-17] mise en service complète, nouveaux [F-18] et [F-19].
- Ocyan 18/12 19:23Z : VPS sous 30 % de CPU (toutes les CPU confondues), tour et portable jusqu'à 85 %. Le rôle eau
  mesure chaque machine contre son plafond (eau_plafonds_pct) ; l'écart entre machines reste affiché pour information.
  Remplace « VPS sous 25 % » et « écart sous 30 points ».
- Ocyan 18/12 19:25Z : modules fondateurs d'abord, dans l'ordre Prometheus, Sloth, Backstage + Tech Insights, écrits
  dans docs/FOCUS.md [F-19] et docs/RAPPELS.md [R-13].
- Tests : tests/test_eau_plafonds.py (rouge sur main, vert ici) ; règles plafonds_eau et fondateurs_d_abord avec leurs
  échantillons fautifs.
