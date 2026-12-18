### Intégration : la vérité ne retélécharge plus une archive déjà là

- 18/12 14:59 ET, passage de la tour en code 2 : GitHub refusait la connexion pendant le retéléchargement de
  sha256sums.txt d'Alertmanager 0.35.1, archive déjà présente et vérifiée. Une archive dont le nom porte la version et
  qui est déjà sur la tour est sautée ; une nouvelle version est téléchargée et vérifiée comme avant.
- Test : tests/test_verite_hors_ligne.py.
