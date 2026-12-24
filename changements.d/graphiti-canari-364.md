## 24/12 : fiche 364 Graphiti — canari câblé sur le test synthétique réel (FOCUS point 6, module 364 EN SERVICE)

- Pourquoi : la fiche 364 (type « garde ») gardait `preuve.canari = {"a_poser": ...}`, un placeholder. Sans canari
  nommé, aucune série 5c n'est générée, donc le module restait bloqué à 4.0 même avec la preuve de travail verte
  (4.5 = 4.5t ET 5c). C'était de la fausse information résiduelle, pas un vrai manque métier.
- Quoi : `preuve.canari` pointe désormais sur `graphiti-preuve`, le test synthétique de bout en bout DÉJÀ décrit par
  la fiche elle-même (faux fait « Pivert travaille pour Alpha » (T1) remplacé par « …pour Beta » (T2), injecté toutes
  les 6 h dans le groupe canari puis relu marqué invalide à la date du remplacement). C'est le seul signal métier de
  bout en bout de Graphiti : rien d'inventé, une série réelle et verte (graphiti-preuve = 1 en direct).
- Test TDD ajouté (tests/test_graphiti_nomad.py) : rouge sur main (canari « a_poser »), vert ici.
- Refs #748 (poser les objectifs Sloth des modules frontière ; ici le module 364 Graphiti, rendu possible par
  l'embedder rapide de PR #757). Une pièce de pagaille « a_poser » de moins vers une seule réalité.
