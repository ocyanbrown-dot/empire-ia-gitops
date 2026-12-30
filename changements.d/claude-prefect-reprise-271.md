### Intégration : reprise zéro-perte des flux Prefect (module 271) — FOCUS point 3

- Module 271 (« Transactions + résultats persistés Prefect ») amené vers PROBATION EN SERVICE (4.5). FOCUS point 3
  (F-03, « Prefect = orchestration : étapes, horaires, reprises, cache ») : une tâche déjà finie n'est JAMAIS refaite
  après une coupure, son résultat persisté est repris (Ocyan 16/12 01:25 « OK je veux tout », zéro perte). Le mécanisme
  existait déjà (persist_result + stockage partagé sur la tour + cache INPUTS) ; il manquait la PREUVE de bout en bout.
- Flux canari-reprise (roles/prefect_worker/files/canari_prefect.py) : deux tâches. etape-persistee persiste son
  résultat (clé de cache = flow_run.id, stable à la reprise), puis le flux s'AUTO-SUSPEND (suspend_flow_run) — le
  sous-processus du run sort, exactement comme une coupure Nomad en plein milieu. Au redémarrage le flux re-tourne depuis
  le haut : etape-persistee revient en « Cached » (résultat réutilisé, pas ré-exécuté), puis etape-finale s'exécute.
  Déployé par la tour seulement, SANS horaire ni étiquette (lancé par la sonde ; pas d'étiquette « reprise » pour que
  l'automatisation zombie→Crashed ne touche jamais un run volontairement suspendu).
- Sonde canari-reprise-prefect (job Nomad batch périodique, toutes les 6 h, VPS) : pilote l'API Prefect du serveur
  (mesh 100.64.0.2:4200), lance le flux, attend l'état Suspended, REPLANIFIE le même run (resume_flow_run), puis PROUVE
  via POST /api/task_runs/filter sur ce run qu'une etape-persistee est « Cached » ET une etape-finale « Completed » ET le
  flux « Completed ». success=true seulement si les trois tiennent ; sinon rouge avec la raison. Battement Gatus
  modules_canari-reprise-prefect (rôle gatus_preuves). Jeton Gatus posé par taches/canari_reprise_prefect_jeton.yml.
- Objectif Sloth slo/prefect-reprise.yaml (prefect-reprise-travail), déclaré dans verite_slo : part du temps où la sonde
  est vue verte par Gatus. Sonde absente = aucune série = objectif illisible (règle 3 de la charte), jamais vert par
  défaut. Preuve de travail de la fiche 271 (docs/SLO_MODULES.json) = cet objectif.
- Correctif (image de la sonde) : le dépôt docker de la tâche `verifie` était `${local.prefect_image}` (le tag seul,
  sans le dépôt), ce que `nomad job validate` ne voit pas mais qui échoue au pull en live (« pull access denied… repository
  does not exist »). Corrigé en `prefecthq/prefect:${local.prefect_image}`, comme nomad/jobs/prefect-worker.nomad.hcl.
