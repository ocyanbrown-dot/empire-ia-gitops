## 23/12 02:40Z : worker du portable nommé « -nomad », Langfuse web à 2,5 Gio (FOCUS point 4)

1. Le worker Prefect du groupe conteneur, posé par Nomad, s'appelait « -docker » : la sonde PrefectWorkerHorsNomad le
   croyait hors de Nomad. Il s'appelle maintenant « -docker-nomad ». Posé en direct à 02:31Z : sonde revenue à 0.
2. Langfuse web mourait 3 fois par heure à 1,5 Gio. Borne à 2,5 Gio, posée en direct à 02:19Z (docker update) ; pic
   mesuré de 2 042 Mio au passage de 02:22Z, sans mort. Tas de Node inchangé (1 Gio).

Tests : tests/test_prefect_worker_conteneur.py, tests/test_swap_plein.py. Refs #730.
