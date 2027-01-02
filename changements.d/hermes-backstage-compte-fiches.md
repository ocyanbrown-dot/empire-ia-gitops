## backstage-catalogue : une fiche de plus que le compte attendu n'est plus une panne (Refs #838)

FOCUS point 4. Le 01/01, #1076 a ajouté la fiche 601. Backstage l'a servie vers 21:21Z, mais Gatus n'a reçu le nouveau
compte que vers 21:38Z. Entre les deux, le catalogue répondait 200 et la sonde, qui exigeait le nombre exact, était rouge.

- `roles/verite/templates/57-verite.yaml.j2` : la condition passe de `==` à `>=`. Une fiche manquante reste rouge.
- Contrepartie : une fiche retirée du dépôt mais encore servie par Backstage n'est plus vue par cette sonde.
- Test : `tests/test_backstage_en_service.py`.
- Non couvert : Backstage est encore remplacé à chaque fiche changée (environ 5 min de coupure), suivi dans #838.
