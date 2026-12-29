## 29/12 15:45Z : Hermes (alertes), bertopic-groupes tué faute de mémoire

FOCUS point 2 (squelette). Refs #755. Alertes TueFauteDeMemoire (tour) et SloBudgetBertopicGroupes, 15:31Z.

- roles/prefect_worker/files/bertopic_groupes.py : la lecture de Langfuse ne garde que le texte, le nom et le modèle de
  chaque génération, au lieu de la génération entière.
- docs/erreurs_connues/prefect_worker.md : panne 39.
- tests/test_bertopic_lecture_allegee.py : rouge sur main, vert sur la tête.
