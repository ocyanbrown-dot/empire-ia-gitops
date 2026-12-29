## 29/12 : #346 canari — correctif interpolation ${} à l'exécution de Nomad (FOCUS point 6)

Refs #402 (module 346). Le job canari-healthchecks passait `nomad job validate` mais échouait à l'EXÉCUTION : Nomad ré-interprète les `${...}` du bloc config au lancement de la tâche (ce que `validate` ne contrôle pas), donc les expansions d'accolades bash `${var:-0}` / `${var%%.*}` — même échappées `$${}` pour HCL — redevenaient `${var:-0}` et Nomad refusait (« Template interpolation doesn't expect a colon »). L'alloc tombait en « Failed Validation » sans jamais tourner.

Corrigé comme le patron éprouvé canari-repartiteur : AUCUNE expansion d'accolades bash dans le config. La reprise des compteurs monotones se fait par `awk '{print int($2)}'` puis une validation `case` (0 si vide/non numérique). Seul `${node.unique.name}` subsiste (vraie interpolation Nomad, dans la contrainte, comme le job healthchecks).

Prouvé EN DIRECT (exécution forcée) : canari-silence passe à `down`, le canal webhook pingue canari-alerte (n_pings=1), le canari écrit `empire_healthchecks_canari_ok 1` (cycles_total=1, echecs_total=0) puis ranime canari-silence ; alloc terminée code 0.

- nomad/jobs/canari-healthchecks.nomad.hcl : lignes de reprise des compteurs réécrites sans `${}`. Comportement du job inchangé par ailleurs ; aucun fichier sous roles/*/files|templates, outils/ ou ci/.
