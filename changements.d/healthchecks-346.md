## 29/12 : #346 healthchecks — veilleur dead-man's-switch auto-hébergé, du décidé à PROBATION EN SERVICE (FOCUS point 6)

Refs #402 (module 346), registre healthchecks. Premier module bâti de zéro après l'épuisement des flips faciles. healthchecks
(`healthchecks/healthchecks`, BSD-3-Clause, décidé par Ocyan 16/12 21:03Z) crie par un autre chemin si Gatus, le relais
d'alertes ou ntfy se taisent : chaque service surveillé pingue un check à cadence fixe, un battement manquant fait passer
le check à « down » et déclenche une alerte en moins de 3 min.

Faits de l'image vérifiés en direct (docker run jetables, nettoyés, 29/12) : `gunicorn` écoute 0.0.0.0:8000 **fixe**
(variable `PORT` ignorée) → bridge CNI, hôte 8114 → conteneur 8000 (8000 pris par honcho) ; `/health` → 200 ; `DB=sqlite`
seul plante → `DB_NAME=/data/hc.sqlite` + volume nommé ; `run.sh` lance `sendalerts` en tâche de fond ; clé API = 32 c
exactement (`set_api_key()` retourne le plaintext, stocke le hash).

- `nomad/jobs/healthchecks.nomad.hcl` : le veilleur, sur la tour (hub toujours allumé ; voit une panne du VPS qui tuerait
  ntfy+Gatus). Bridge 8114→8000, santé `/health`, base SQLite sur le volume nommé `empire_healthchecks_donnees` (jamais
  recréée vide), `SECRET_KEY` par variable Nomad posée hors-Git (dépôt public). Image figée par empreinte + commentaire
  renovate. `nomad job validate` propre.
- `nomad/jobs/canari-healthchecks.nomad.hcl` : la **preuve métier**, toutes les heures depuis la tour. Il rafraîchit le
  check `canari-silence`, se tait ~2,5 min (timeout 1 min + grace 1 min → down vers 2 min), puis vérifie via l'API
  `/api/v3/checks/` les deux faits : `canari-silence` est passé à **down** ET `canari-alerte` a reçu un ping (son
  `url_down` de webhook est l'URL de ping de `canari-alerte`, donc pingué seulement si l'alerte part vraiment). Rien de
  câblé : un flip manqué ou une alerte muette donne `ok=0` et brûle le SLO. Sortie node_exporter textfile
  (`empire_healthchecks_canari_ok` + deux compteurs monotones), patron `canari-repartiteur`.
- `slo/healthchecks.yaml` (Sloth) : SLO `healthchecks-silences-alertees`, part des cycles canari réussis, objectif 99 %
  (= « 100 % des silences alertés < 3 min » avec budget). Déclaré dans `roles/verite` (`verite_slo`).
- `docs/SLO_MODULES.json` : fiche #346, preuve recâblée sur `empire_healthchecks_canari_ok` (niveaux 2/3/4 et canari 5c)
  et `travail` en forme Sloth `[[healthchecks, healthchecks-silences-alertees]]` (au lieu de `a_poser`, qui plafonne à
  4.0) ; `sli_requete` et `verificateur` mis au réel (métrique textfile du canari, non plus une sonde Gatus à poser).
- `docs/erreurs_connues/healthchecks.md` : bootstrap hors-Git (SECRET_KEY, projet + clé API + checks + canal webhook) et
  pannes connues. Les secrets ne sont jamais commités.

Comportement inchangé côté scripts existants : aucun fichier sous `roles/*/files|templates`, `outils/` ou `ci/` n'est
touché (preuve rouge-vert non requise, `ci/preuve_rouge_vert.py`). La montée à PROBATION EN SERVICE (4.5) suit le premier
cycle canari vert ; EN SERVICE (5) suit la fenêtre de budget 30 j.
