### Intégration : workers Prefect, un seul chemin de soumission et garde de la meta

- Le job prefect-worker n'est posé que sur les clients qui annoncent leur file Prefect (contrainte is_set sur
  meta.prefect_file) : aucun worker sans file ni limite avant que la meta arrive par la minuterie root.
- Les jobs de nomad/jobs ne sont soumis que par le play « Jobs Nomad » du VPS ; le rôle nomad ne les soumet plus une
  seconde fois. Commentaire périmé (workers dans brouillons) corrigé.
