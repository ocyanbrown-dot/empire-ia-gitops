### Hermes : gatus-fonctions ne demande plus que le dernier résultat de chaque sonde (FOCUS point 4, #730)

- Tué faute de mémoire sur la tour le 24/12 à 16:09Z (limite 128 Mio, mémoire en hausse depuis 10 h). Le script
  demandait 1000 résultats par sonde à Gatus et n'en lit qu'un : pageSize=1, 71 Ko au lieu de 4,3 Mo, même compte.
