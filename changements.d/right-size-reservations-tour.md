## 01/01 6:55 PM ET : right-size réservation CPU fantôme redis-cache 200→100 (FOCUS point 3)

Refs #723, #722. Le right-size des réservations CPU fantômes de la tour sert directement l'eau
([F-03] : chaque machine porte une part équitable de sa capacité). Baisser une réservation
surdimensionnée rend de la capacité d'ordonnancement sans brider le service : la réservation CPU
Nomad est une indication de placement, pas un plafond — il n'y a aucun `cpu_hard_limit` sur cette
tâche, donc le service peut toujours burster sur le CPU libre.

Mesure (tour :9095) : pic CPU réel sur 3 jours,
`max_over_time(sum by(exported_job,task)(nomad_client_allocs_cpu_total_ticks{machine="tour"})[3d:5m])`,
comparé à la réservation `nomad_client_allocs_cpu_allocated`. Pas un instantané (leçon « réservations =
pic réel » : un snapshot au creux ment).

- nomad/jobs/redis-cache.nomad.hcl, tâche « redis » : `resources.cpu` 200 → 100 MHz. Pic 3 j mesuré =
  16 MHz (cache RedisVL #286, au repos l'essentiel du temps). 100 MHz = plancher retenu (≈6× le pic,
  coussin large ; jamais sous 100 ni sous 1,4× le pic). `memory`/`memory_max` inchangés (risque OOM).
  Aucun `cpu_hard_limit` activé. Preuve métier inchangée : sonde canari-redisvl. Libère 100 MHz de
  réservation sur la tour. Réversible : une seule valeur dans un HCL.

Les autres gros postes de la tour ont été mesurés et NON touchés car sous-réservés au pic 3 j (réservé ≤
pic) ou déjà au plancher, ou parce qu'ils portent `cpu_hard_limit = true` (la réservation y devient un
plafond dur — baisser briderait, cf. #722/#723 sur stackstorm) : langfuse, honcho, prefect-worker,
backstage, verite-prometheus, cadvisor, node-exporter, openbao, stackstorm/st2actionrunner.
