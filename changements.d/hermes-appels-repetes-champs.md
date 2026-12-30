## 30/12 01:10Z : appels-repetes ne garde que les champs qu'il lit (FOCUS point 3)

Suite de #916 : modelParameters (définitions d'outils) pesait encore 15 Mo par page de 250 générations. alleger() garde
maintenant une liste de champs, au lieu d'en retirer deux.

Test : tests/test_appels_repetes_lecture_allegee.py (rouge avant, vert après). Refs #763.
