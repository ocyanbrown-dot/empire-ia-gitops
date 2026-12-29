## Réconciliateur : un relevé de place du portable qui dépasse son délai ne coupe plus tout le passage — FOCUS point 6

Dernier maillon de la convergence dépôt→live, après #868, #869 et #871. La tâche
`roles/portable_windows/tasks/place.yml` (« Place sur le disque C du portable, dossier par dossier ») fait un
inventaire **en lecture seule** du disque C (`robocopy /L /S` sur tout C: + `DISM /AnalyzeComponentStore`). Sur ce
portable elle dépasse les 900 s de son `timeout:`.

Le mot-clé `timeout:` d'Ansible (comme `task_timeout`) lève une **erreur fatale** *avant* l'évaluation de
`failed_when` : le `failed_when: false` déjà posé ne la rattrape pas. Résultat : `portable failed=1`, `ansible-pull`
rend le code 2, tout le passage est marqué en échec — **alors que la tour et le VPS ont déjà tout appliqué**
(`etat/resume_gitops_tour.txt`, passage du 29/12 06:29Z : `tour failed=0`, `vps failed=0`). Le réconciliateur ne
déclarait donc jamais la convergence finie.

Correctif : le relevé est enveloppé dans un `block`/`rescue` (seul un rescue attrape un dépassement de `timeout:`).
Si la mesure dépasse le délai, on note « non terminé » dans `etat/portable_place.txt` et le passage **continue** ;
la mesure elle-même est inchangée. Une fois un passage réussi, `.echec` est retiré et le réconciliateur se calme
(sortie 75) jusqu'au prochain commit. Le rôle `portable_windows` est exempt de Molecule ([R-20]) ; sa base de
pannes connues gagne une ligne (`docs/erreurs_connues/portable_windows.md`, ligne 10).

Refs #876
