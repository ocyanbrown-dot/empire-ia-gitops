## 02/01 : le canari de Montage MPT télécharge de nouveau le rendu (FOCUS point 6)

Alerte `SondeGatusRouge` sur `canari-montage-mpt`, rouge depuis 05:23Z (00:23 à Toronto), 404. Le montage réussit ; seul
le téléchargement de la sonde échoue, et le défaut se reproduit à 07:33Z.

- Cause : #982 fait retirer « tasks/ » par `extraire_chemin_video`, alors que `url_rendu` (#985) l'attend. La sonde
  demandait `/<id>/final-1.mp4` (404) au lieu de `/tasks/<id>/final-1.mp4` (200). Chaque fonction avait son test vert,
  aucun ne les enchaînait.
- `roles/verite/files/mpt_canari.py` : `url_rendu` remet « tasks/ » s'il manque.

Test : tests/test_mpt_canari.py::test_chemin_extrait_de_la_tache_puis_telecharge (rouge avant, vert après). Refs #342.
