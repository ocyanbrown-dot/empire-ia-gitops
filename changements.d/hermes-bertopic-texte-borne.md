## 29/12 17:15Z : Hermes (alertes), bertopic-groupes encore au plafond de mémoire après #895

FOCUS point 2 (squelette). Refs #755. Alerte SloBudgetBertopicGroupes.

- roles/prefect_worker/files/bertopic_groupes.py : le texte gardé est borné à CARACTERES_MAX (2 000), la part que les
  vecteurs lisent. Mêmes vecteurs ; les mots de chaque groupe viennent maintenant de ce début de texte.
- docs/erreurs_connues/prefect_worker.md : panne 39 complétée.
- tests/test_bertopic_lecture_allegee.py : test ajouté, rouge sur main, vert sur la tête.
