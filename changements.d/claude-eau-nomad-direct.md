### Intégration : eau.txt montre Nomad et la machine réelle de chaque exécution ([R-18], preuve de Nomad par défaut)

- roles/eau/files/eau_mesure.py : allocs_nomad (API officielle de Nomad, GET /v1/nodes et /v1/allocations, jobs en cours par machine) et hotes_prefect (infrastructure_pid posé par le worker officiel de Prefect, hôte réel de chaque exécution des 15 dernières minutes), écrits dans etat/eau.txt et eau.json.
- roles/eau : eau_api_nomad (serveur Nomad sur la tour) dans la conf de la mesure.
- tests/test_eau_nomad_direct.py : rouge d'abord, puis vert.
