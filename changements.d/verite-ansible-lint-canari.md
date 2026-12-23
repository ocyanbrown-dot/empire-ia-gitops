## 23/12 : #345 ansible-lint — vrai canari témoin (job Nomad canari-ansible-lint) + flip 4.0 → 4.5 (issue #448, FOCUS point 6)

- #345 (ansible-lint, type garde) était bloqué sous 4.0 : `preuve.travail` câblé (sonde `ansible-lint-barriere` live sur
  l'API GitHub Actions de `barrieres.yml`), mais `preuve.canari = {"a_poser": …}` → condition (c) du template
  `regles_niveaux.yml.j2` jamais satisfaite, et `sli_requete` encore en « sonde à poser » alors que `ansible-lint-barriere`
  est live. S'ajoutait un faux positif CI qui laissait la barrière main rouge (corrigé à part, PR #753 / #674).
- Nouveau canari de bout en bout, sur le patron prouvé de `canari-conftest` (#158) et `canari-lychee` (#347) :
  **`nomad/jobs/canari-ansible-lint.nomad.hcl`** (batch périodique 6 h, heure de Toronto, contrainte tour, 2 tâches).
  La tâche `verifie` (image `python:3.12-slim`, mêmes versions figées que la barrière : `ansible-core==2.21.7`,
  `ansible-lint==26.11.1`) relit un playbook témoin volontairement fautif (une tâche `shell` sans nom) : ansible-lint
  DOIT le refuser (code de sortie non nul **et** règle `command-instead-of-shell` vue). La tâche `pousse` (image
  `curlimages/curl`, car l'image python n'a pas de quoi pousser proprement le secret) lit le résultat dans `/alloc/data`
  et pousse le battement Gatus `modules_ansible-lint-temoin` success=true seulement si détection ; sinon rouge avec la
  raison. Prouve la vraie fonction (REFUSER un playbook fautif), pas la liveness.
- Câblage : endpoint `external-endpoints` **`ansible-lint-temoin`** ajouté à
  `roles/gatus_preuves/templates/56-modules.yaml.j2` ; jeton Gatus du job posé dans la variable Nomad
  `nomad/jobs/canari-ansible-lint` par **`taches/canari_ansible_lint_jeton.yml`** (lu sur le VPS
  `~/.config/empire/gatus.env`, jamais dans Git, jamais affiché ; importé dans `site.yml`) ; fiche
  `docs/SLO_MODULES.json` #345 : `sli_requete` véridique (sonde `ansible-lint-barriere` live) + `preuve.canari.promql`
  sur `ansible-lint-temoin`.
- Déployé live (réconciliateur gelé #714) : var posée, job `nomad job run` + force (CANARI_ANSIBLE_LINT_OK, code non nul
  et `command-instead-of-shell` vus), endpoint ajouté à la config Gatus du VPS + redémarrage Gatus (métriques external
  repeuplées, aucune régression — niveaux gardés par R3 pendant le transitoire), puis re-render CHIRURGICAL de
  `niveaux.yml` sur la tour + reload Prometheus (promtool SUCCESS 1927 règles, reload 200). Ne touche NI Hermes NI
  traefik NI les portables ; ne dégèle PAS le réconciliateur.
- Vérifié live : deux battements `gatus_results_endpoint_success{name="ansible-lint-temoin"} = 1` (succès réels du
  canari). Le flip final à 4.5 suit la remise à la vérité de la barrière main (PR #753) : une fois `ansible-lint-barriere`
  reverte et le budget SLO court reconstitué (page éteinte), `empire:module:niveau{numero="345"}` atteint 4.5.
- Refs #448.
