## 01/01 18:19Z : fleet pint-gate, barrière CI anti-sélecteur-PromQL-mort (FOCUS point 4)

**Quoi.** Adoption de cloudflare/pint (linter de règles Prometheus) comme barrière CI préventive.
- `roles/outils_utilisateur` : binaire `pint` figé dans `outils_binaires` (v0.91.0, somme SHA-256 officielle liée à sa
  version, archive tgz). Le binaire dans l'archive s'appelle `pint-linux-amd64`, à la racine : déclaré via la convention
  `membre` déjà sur main (celle de gh, #1068), sans `strip` ; la tâche de copie installe le membre extrait sous `pint`.
- `ci/pint/.pint.hcl` + `ci/pint/lint.sh` : rendent les règles (niveaux et verite, comme Ansible) et les passent à pint.
  `ci/pint/rules_diff.py` isole les règles qu'une PR change.
- `.github/workflows/pint.yml` : sur chaque PR, `pint --offline lint` (barrière dure, fautes statiques) ; étage EN LIGNE
  `promql/series` (le sélecteur mort) gardé par `vars.PINT_ONLINE`, à activer quand le CI aura un accès Prometheus.

**Pourquoi (FOCUS point 4 [F-04], charte).** Le calcul des niveaux repose sur des preuves dont le `source`/`promql`
interroge une VRAIE série live (règle 9). Un sélecteur qui ne matche plus aucune série — « adresse périmée après
découplage » (ex. `probe_success{instance="127.0.0.1:4200"}` laissé après le déménagement de Prefect) — rend la preuve
illisible en silence et laisse le module coincé. `promql/series` refuse ce sélecteur mort au CI, avant fusion : c'est
l'auto-guérison à la source, au service aussi de [F-06] (la mesure « tous les modules EN SERVICE » ne peut plus être
corrompue sans un cri). Preuve rouge→vert : `tests/test_pint_gate.py` ([F-16]). Côté cluster, pint atteint déjà
Prometheus (`ci/pint/lint.sh` joue `promql/series` contre les vraies séries).
