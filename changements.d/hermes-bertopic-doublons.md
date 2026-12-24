### bertopic-groupes : un seul calcul par début de texte (FOCUS point 2, #755)

- vecteurs() écartait les doublons sur le texte entier alors que seuls les 2 000 premiers caractères partent à Ollama : les
  textes au même début étaient recalculés sur la tour. Un seul envoi et une seule ligne de cache par clé maintenant.
  Test : tests/test_bertopic_groupes.py, test_deux_textes_au_meme_debut_ne_sont_envoyes_qu_une_fois.
