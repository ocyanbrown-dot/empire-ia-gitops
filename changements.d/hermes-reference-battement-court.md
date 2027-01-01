## derive-reference : un battement effacé par Gatus n'est plus pris pour une référence morte (Refs #1071, #992)

FOCUS point 4. Le 01/01 à 20:45Z, `ReferenceMorte` s'est allumée sur la preuve canari du module 158, alors que le
sélecteur est bon. Le canari `conftest-temoin` a réussi vers 18:42Z, puis un rechargement de Gatus a effacé sa mesure
après 4 minutes. Le détecteur regardait toutes les 10 min et n'a rien vu sur 6 h.

- `outils/derive_reference.py` : pas de 1 min au lieu de 10, fenêtre de 7 h au lieu de 6 (le canari passe toutes les 6 h).
- Contrepartie : une vraie référence morte est signalée 1 h plus tard.
- Test : `tests/test_derive_reference_battement_court.py`, avec les heures relevées dans Prometheus.
