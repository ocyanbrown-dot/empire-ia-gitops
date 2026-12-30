## 30/12 00:30Z : le worker Prefect du VPS peut monter à 1 Go, un flux était tué à 300 Mo (FOCUS point 3)

appels-repetes a été tué par le noyau à 00:15Z : limite de la tâche atteinte, 3,6 Go disponibles sur le VPS. Réserve
inchangée (300), memory_max = 1024 sur le groupe vps, comme le groupe linux depuis le 20/12.

Test : tests/test_prefect_worker_memoire_flux.py (rouge sans memory_max, vert avec). Refs #763.
