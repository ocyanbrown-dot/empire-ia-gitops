## Gate roles_a_jouer : un script de canari re-pose sa variable Nomad (fin du faux « déployé »)

Refs #114. FOCUS point 6 (tous les modules EN SERVICE selon la charte) : un module n'est vraiment EN SERVICE que si son
canari déployé tourne le code du dépôt, pas un ancien.

`roles/ansible_pull/files/roles_a_jouer.py` suit désormais les `import_tasks:` du corps d'un play et lit ce que ces
tâches lisent. Un commit qui ne touche QUE le script d'une sonde canari (`roles/verite/files/<x>_canari.py`, lu par un
jeton `taches/<x>_jeton.yml` via `lookup('file', playbook_dir ~ '/roles/verite/files/<x>_canari.py')`) rejoue maintenant
les tâches propres du play « Jobs Nomad » (MARQUE_TACHES) : la variable Nomad du job est re-posée et le canari tourne le
nouveau script. Avant, le play était sauté (seul le rôle propriétaire du fichier était vu), la variable restait périmée
et le job tournait l'ancien script — un faux « déployé » qu'on contournait en touchant aussi le `.hcl`. Le même lien
sert les sondes `gatus_fonctions` et `reequilibreur`.

Le harnais de passage (`taches/passage_debut.yml` / `passage_fin.yml`, qui LANCENT `roles_a_jouer.py` et le nomment) est
exclu de ce lien, sinon tout play dépendrait de ce fichier-ci et serait rejoué dès qu'on le corrige.

Preuve : `tests/test_job_nomad_sans_rejeu.py` — `test_un_script_de_canari_repose_sa_variable` (rouge sur la base, vert
sur la tête) et `test_le_harnais_de_passage_n_est_pas_une_lecture` (garde l'exclusion du harnais).
