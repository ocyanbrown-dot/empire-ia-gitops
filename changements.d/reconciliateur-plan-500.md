## Réconciliateur : un plan Nomad qui répond 500 sur un job périodique ne coupe plus tout le passage — FOCUS point 6

La tâche « Plan (0 = rien à changer, 1 = changement à appliquer) » de `site.yml` lance `nomad job plan` sur chaque
`nomad/jobs/*.nomad.hcl`. Sur 13 jobs (canari-ansible-lint, canari-cache-litellm, canari-claude-rc, canari-conftest,
canari-lychee, canari-nomad, canari-openbao, canari-route, canari-uv-prefect, racine-releve, session-commande,
session-commande-origine) le dry-run de Nomad 2.1.1 répond :

```
Error during plan: Unexpected response code: 500
(rpc error: error updating job summary: unable to find task group in the job summary: canari)
```

Ce sont les jobs périodiques et paramétrés dont le groupe ne porte pas le nom du job (groupe `canari`, `releve`,
`commande`). Les jobs **tournent très bien** — `nomad job run` réussit, mais ni `nomad system reconcile summaries` ni
une nouvelle soumission ne lèvent le 500 du **plan** : c'est un bug du chemin dry-run de Nomad, pas un état à réparer.
Avec `failed_when: plan_nomad.rc not in [0, 1]`, ce rc 255 faisait échouer la tâche → tout le passage du réconciliateur
s'arrêtait là, donc **aucune convergence dépôt→live** (c'est ce qui bloquait l'`apply` réactivé une fois les bugs du
reload Prometheus (#868) et du `None` de passage_litellm (#869) réglés).

Correctif : `failed_when` ne fait plus échouer la tâche pour ce 500 précis (rc 255 **et** stderr contenant
`error updating job summary`). Ces jobs sont alors ni « changement » ni « échec » (rc 255 ≠ 1, donc l'étape de
soumission ne les resoumet pas) ; le passage continue et applique les vrais changements des jobs évaluables. Toute
autre erreur (rc 255 sans ce message, ou un autre code) fait toujours échouer la tâche. La dérive éventuelle de ces
jobs non planifiables est suivie à part (détection de dérive Nomad, chantier en cours).

Refs #658
