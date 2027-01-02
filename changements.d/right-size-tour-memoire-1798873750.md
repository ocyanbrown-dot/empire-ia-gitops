## 02/01 : right-size mémoire tour, libère le mur de réservations Nomad qui bloque la mise en service (FOCUS point 6)

La tour (seul node.class=calcul) avait ses réservations mémoire Nomad à 100 % (13 GiB/13 GiB,
30 allocs) alors que le RSS réel mesuré est ~9 GiB. Nomad refusait donc tout nouveau placement
(« Dimension memory exhausted on 1 nodes »), ce qui a fait chuter EN SERVICE et bloque ARGENT,
la migration docker et la bascule shopify-mcp (FOCUS point 6 : chapitre terminé = TOUS les modules
EN SERVICE — impossible tant qu'on ne peut rien placer).

L'oversubscription mémoire est activée sur le scheduler (vérifié live :
MemoryOversubscriptionEnabled=true) : `memory` est la RÉSERVATION qui compte au mur, `memory_max`
est le plafond de burst qui ne compte pas. On baisse donc la réservation de trois jobs nettement
sur-réservés, au-dessus de leur pic RSS observé sur 2 jours, en gardant `memory_max` intact (le
burst reste couvert, zéro risque d'OOM) :

- backstage (tâche backstage) : `memory` 1024 → 512 MiB. Pic RSS 2j du job = 364. memory_max 2048 conservé.
- prefect-server (tâche prefect) : `memory` 1024 → 512 MiB. Pic RSS 2j = 362. memory_max 3072 conservé.
- redis-cache (tâche redis) : `memory` 256 → 160 MiB. Pic RSS 2j = 7, et redis est borné à
  `--maxmemory 128mb` → 160 couvre 128 Mo de données + surcharge. memory_max 384 conservé.

Total libéré sur la tour ≈ 1,1 GiB, de quoi replacer l'image+service shopify-mcp et laisser les
modules churnés remonter. Ne touche NI la logique métier, NI les données, NI une sauvegarde
(restic écarté : templaté en systemd, sacré). Entièrement réversible (remonter les `memory`).
Mesuré avant d'agir : réservé vs pic RSS 2j via nomad_client_allocs_memory_{allocated,rss}. Refs #967.
