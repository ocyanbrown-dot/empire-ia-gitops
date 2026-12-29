## Détection de dérive Nomad : le dépôt et les jobs live comparés en continu, alerte si ça diverge — FOCUS point 6

Fil 3 de l'auto-guérison (MAPE-K, étape *Monitor*) : jusqu'ici rien ne voyait un job Nomad dont le spec **live**
diffère du **dépôt** (le cas `disconnect` passait inaperçu ; `roles/derive` ne faisait qu'un `git status` d'hôtes).

Nouveau job Nomad périodique `derive-nomad` (`nomad/jobs/derive-nomad.nomad.hcl`) : batch toutes les 15 min (heure de
Toronto), `prohibit_overlap`, **épinglé sur la tour** par `constraint ${node.unique.name} = tour` (le clone GitOps y
vit). Il lit chaque `nomad/jobs/*.nomad.hcl` du clone `valide` et lance `nomad job plan` par job :

- **dérive** = le plan montre des lignes `+/-`, `+ ` ou `- ` (tête de sortie, avant « Scheduler dry-run: ») ;
- **non évaluable** (exclu) = le 500 « error updating job summary » des jobs périodiques/paramétrés (cohérent #871/#658)
  ou toute « Error during plan » ;
- **ignoré** = `backstage`/`backstage-image` (NOMAD_VAR de déploiement, faux positifs).

Il écrit `/var/lib/prometheus/node-exporter/empire_nomad_derive.prom` (par job + `_total`/`_ok`/`_non_eval`/`_erreur`/
`_ignore`/`_horodatage`, écriture atomique mkstemp+rename). Deux règles Prometheus (`regles_verite.yml.j2`, groupe
`garde_derive`) : `NomadSpecDerive` (page si `empire_nomad_derive_total > 0` pendant 20 min — signale, l'humain/agent
tranche le sens, jamais d'« auto newest wins ») et `NomadDeriveReleveMuet` (avertit si le relevé est muet > 1 h).

Route naturelle (identité `passerelle` + `secrets/passerelle.env`) comme `racine-releve`. Validé : `nomad job validate`
rc 0, `nomad job plan` crée proprement (essai live : dérive=4, erreur=0) ; `promtool check rules` sur les deux alertes
rendues = SUCCESS. Rôle `verite` exempt de Molecule ([R-20]) et sa base de pannes connues (`verite.md`) existe ([R-15]).

Refs #872
