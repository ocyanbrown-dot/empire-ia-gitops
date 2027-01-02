## 02/01 : canari Instaloader, l'import oublié du jeton est posé (FOCUS point 6)

Issue #462. `taches/instaloader_canari_jeton.yml` (#1113) n'était importé nulle part dans `site.yml` : la variable Nomad
`nomad/jobs/canari-instaloader` n'existait pas, le canari du 02/01 attendait son gabarit sans fin et `slo-instaloader`
restait sans mesure. L'import est ajouté au play « Jobs Nomad », et le commentaire du bloc yt-dlp retrouve son fichier.

Garde de la classe : `tests/test_jetons_canari_importes.py` refuse tout `taches/*_jeton.yml` que `site.yml` n'importe pas
(rouge sur main, vert ici).
