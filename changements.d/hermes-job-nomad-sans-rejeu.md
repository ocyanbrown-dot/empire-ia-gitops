## 30/12 05:10Z : un job Nomad changé ne rejoue plus les rôles qui citent un autre job (FOCUS point 6)

`roles_a_jouer.py` rejouait tout rôle qui nomme un fichier de `nomad/jobs/` dès qu'un autre job de ce dossier changeait.
`verite` et `prefect_worker` citent des jobs précis en commentaire. #928 ne changeait que deux jobs et une note : passage
de 650 s. Un rôle est maintenant rejoué s'il nomme le job changé, le dossier entier ou un motif (`*`, `{{ }}`). Les jobs
sont toujours soumis par leur propre play.

Test : tests/test_job_nomad_sans_rejeu.py. Refs #876.
