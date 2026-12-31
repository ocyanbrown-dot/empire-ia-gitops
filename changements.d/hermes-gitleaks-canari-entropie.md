### etat_runtime : le canari de gitleaks ne tire plus un faux jeton que gitleaks ignore exprès (FOCUS point 4)

- `slo-gitleaks` rouge le 31/12 à 16:14Z après un seul canari à 0 (même raté isolé le 27/12). Le jeton était tiré avec
  répétitions, et la règle AWS de gitleaks ignore un jeton dont l'entropie ne dépasse pas 3.
- 16 lettres toutes différentes : le canari reste aussi strict, sans tirage raté. Refs #1007.
- Lien avec ces deux passages très probable, non prouvé (jeton supprimé après l'essai). Si un 0 revient, c'est gitleaks.
- Preuve : tests/test_gitleaks_canari_entropie.py.
