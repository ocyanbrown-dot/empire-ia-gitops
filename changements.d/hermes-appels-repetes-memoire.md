## 30/12 00:50Z : appels-repetes ne garde plus les textes entiers de Langfuse en mémoire (FOCUS point 3)

Le flux prenait environ 2,3 Go sur le VPS (RAM et swap) et a été tué à 00:15Z. Il garde maintenant, page par page, le nom,
le modèle, l'empreinte et 160 caractères. Même lecture allégée pour squelette.py. Résultat du regroupement inchangé.

Test : tests/test_appels_repetes_lecture_allegee.py (rouge avant, vert après). Refs #763.
