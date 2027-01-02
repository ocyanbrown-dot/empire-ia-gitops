## 02/01 : right-size mémoire tour — langfuse (clickhouse/minio/postgres), 2e vague (FOCUS point 6)

Suite du right-size des réservations mémoire de la tour (saturée à 13 GiB/13 GiB, bloque tout
placement — FOCUS point 6 : chapitre terminé = TOUS les modules EN SERVICE, impossible tant qu'on
ne peut rien placer). Oversubscription active (memory=réservation, memory_max=burst, vérifié live).
On baisse trois tâches de langfuse nettement sur-réservées, au-dessus de leur pic RSS 2 jours
mesuré par tâche, memory_max conservé (burst couvert) :

- clickhouse : `memory` 896 → 640 MiB (pic 519, memory_max 1500 conservé).
- minio : `memory` 192 → 160 MiB (pic 101, memory_max 300 conservé).
- postgres : `memory` 96 → 64 MiB (pic 38, memory_max 400 conservé).

Les tâches web (pic 1453 > réservé 768) et worker (pic 381 > réservé 320) bursteent déjà au-delà
de leur réservation : NON touchées. ≈ 320 MiB libérés de plus sur la tour, réversible, aucune
donnée ni logique métier touchée. Refs #967.
