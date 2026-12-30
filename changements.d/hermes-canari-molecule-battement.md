## canari-molecule : le battement Gatus part vraiment (FOCUS point 4)

Closes #935.

- **Panne** : `modules_molecule-temoin` rouge depuis le 30/12 vers 10:11Z, alors que les 5 derniers passages du canari
  finissent en succès dans Nomad.
- **Cause** : le script envoie son battement avec `wget`, absent de `python:3.12-slim` ; `|| echo` cachait l'échec.
- **Correctif** : envoi avec Python, déjà dans l'image. Un battement non envoyé fait maintenant échouer le passage.
- **Test** : `tests/test_canari_molecule_battement.py` joue la fonction d'envoi sans `wget`, contre un faux Gatus.
- **Preuve attendue** : sonde verte après le passage de 13:47Z.
- **Retour arrière** : revenir au commit précédent.
