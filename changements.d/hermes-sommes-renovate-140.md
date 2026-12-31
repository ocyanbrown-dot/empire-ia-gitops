## 31/12 : sommes SHA-256 de TruffleHog et cAdvisor relues après #140 (FOCUS point 6)

Le passage GitOps de la tour qui suit #140 (mises à jour de la semaine) est sorti avec le code 2 à 22:25Z : module 16
descendu de 5 à 3. #140 monte TruffleHog (3.100.1 vers 3.101.0) et cAdvisor (0.61.1 vers 0.62.0) sans leurs sommes : le
téléchargement est vérifié avec la somme de l'ancienne version et ne peut pas réussir.

- `roles/outils_utilisateur`, `nomad/jobs/prefect-worker.nomad.hcl` : somme de `trufflehog_3.101.0_linux_amd64.tar.gz`.
- `nomad/jobs/cadvisor.nomad.hcl` : somme de `cadvisor-v0.62.0-linux-amd64`.

Sommes lues dans le champ `digest` de l'API des releases GitHub de chaque dépôt officiel. Test qui montre le défaut :
`tests/test_renovate_couverture.py::test_somme_figee_suit_sa_version` (déjà présent).
