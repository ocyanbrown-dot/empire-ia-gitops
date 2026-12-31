## 31/12 17:55Z : session Claude, #364 Graphiti : fenêtre d'attente de la preuve montée à 90 min (FOCUS point 6)

Issue #941 (la preuve `graphiti-preuve` échoue par intermittence, alerte SloBudgetGraphitiTravail). Module 364 plafonné
à 4.0 : lu dans Prometheus de la tour à 17:5xZ, `slo:sli_error:ratio_rate6h{sloth_service="graphiti"}` = 1 (100 %
d'erreur) et le battement `gatus_results_endpoint_success{name="graphiti-preuve"}` oscille 0/1 sur 48 h (longues plages
à 0 = passages coupés). Le passage périodique du 31/12 09:17 (alloc 193a1f82, sur la tour) a tourné 52 min puis échoué.

Cause racine : la tâche canari ne fait que SONDER (boucle de `search_memory_facts` toutes les 20 s) ; la lenteur vient du
SERVEUR graphiti qui traite les 2 `add_memory` en série (SEMAPHORE_LIMIT=1 : embedder nomic sur CPU + extraction GLM),
8 à 13 min l'épisode, davantage sous charge. `--attente` était de 3000 s (50 min), réglé le 24/12 ; depuis, ~10 modules
de plus sont EN SERVICE et la tour est plus contendue, si bien que 50 min ne couvrent plus les 2 épisodes aux pics de
charge → battement rouge → budget d'erreur brûlé → jamais 4.5. La preuve elle-même est inchangée (fait Alpha relu
invalide à la date T2, fait Beta valide, recherche temporelle `invalid_at_after=T1`) : seule la patience monte.

- roles/graphiti_tour/defaults/main.yml : `graphiti_tour_preuve_attente_s` 3000 → 5400 s.
- nomad/jobs/graphiti-preuve.nomad.hcl : argument `--attente` 3000 → 5400 ; commentaire refait (fenêtre du serveur,
  `prohibit_overlap` + cron 6 h = 360 min, un passage de 90 min ne croise jamais le suivant).
- tests/test_graphiti_nomad.py (`test_arguments_de_la_preuve_suivent_le_role`) garde l'argument du job égal au défaut :
  les deux passent de 3000 à 5400 ensemble, le test reste vert.
- La contention de fond (tour saturée en réservation) relève de #1010 (right-size claude-rc) et du rééquilibreur, hors
  de ce lot ; ce changement rend la preuve fiable dès maintenant, sans toucher ni le serveur ni le quota GLM partagé.
