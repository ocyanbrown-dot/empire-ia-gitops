## 23/12 : #347 lychee — vrai canari témoin (job Nomad canari-lychee) + flip 4.0 → 4.5 (issue #386, FOCUS point 6)

- #347 (lychee, type garde) était bloqué à 4.0 : `preuve.travail` câblé (#750, sonde `barriere-lychee` live-verte sur
  l'API GitHub Actions), mais `preuve.canari = {"a_poser": …}` → condition (c) du template `regles_niveaux.yml.j2`
  jamais satisfaite, et `sli_requete` encore en « sonde à poser » alors que `barriere-lychee` est live (=1).
- Nouveau canari de bout en bout, sur le patron prouvé de `canari-conftest` (#158) : **`nomad/jobs/canari-lychee.nomad.hcl`**
  (batch périodique 6 h, contrainte tour, 2 tâches). La tâche `verifie` (image `lycheeverse/lychee`) rejoue le lien mort
  témoin `ci/echantillons/lien_mort.txt` (`http://127.0.0.1:9/…`, connexion refusée) : lychee DOIT le voir (code de
  sortie 2). La tâche `pousse` (image `curlimages/curl`, car l'image lychee n'a ni wget ni curl) lit le résultat dans
  `/alloc/data` et pousse le battement Gatus `modules_lychee-temoin` success=true seulement si le code vaut 2 et que le
  lien mort apparaît ; sinon rouge avec la raison. Prouve la vraie fonction (DÉTECTER un lien mort), pas la liveness.
- Câblage : endpoint `external-endpoints` **`lychee-temoin`** ajouté à `roles/gatus_preuves/templates/56-modules.yaml.j2` ;
  jeton Gatus du job posé dans la variable Nomad `nomad/jobs/canari-lychee` par **`taches/canari_lychee_jeton.yml`** (lu
  sur le VPS `~/.config/empire/gatus.env`, jamais dans Git, jamais affiché ; importé dans `site.yml`) ; fiche `docs/SLO_MODULES.json`
  #347 : `sli_requete` véridique (sonde barriere-lychee live) + `preuve.canari.promql` sur `lychee-temoin`.
- Déployé live (réconciliateur gelé #714) : var posée, job `nomad job run` + force (CANARI_LYCHEE_OK, code 2 vu),
  endpoint ajouté à la config Gatus du VPS + redémarrage Gatus (métriques external repeuplées, aucune régression —
  niveaux gardés par R3 pendant le transitoire), puis re-render CHIRURGICAL de `niveaux.yml` sur la tour + reload
  Prometheus (promtool SUCCESS 1920 règles, reload 200). Ne touche NI Hermes NI traefik NI les portables ; ne dégèle
  PAS le réconciliateur.
- Vérifié live : `gatus_results_endpoint_success{name="lychee-temoin"} = 1` ; `empire:module:niveau{numero="347"} = 4.5`.
- Refs #386.
