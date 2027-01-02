## 02/01 : 268 restic — verrou perime retire avant forget (FOCUS point 5, Refs #268)

- `forget --prune` echouait (`forget-code-11`) sur un verrou perime (proprietaire mort) que `--retry-lock 2h` n'enleve pas -> cycle en echec, `restic-vps.etat=0`, battement `sauvegarde-restic` rouge, 268 coince a 1 (panne connue #6).
- Correctif : `restic unlock` (verrous perimes seulement, proprietaire mort) avant le backup dans `restic-sauvegarde.sh` et `restic-copie-portable.sh` ; aucune donnee touchee, jamais un run concurrent vivant.
- Copie portable deplacee portable1 (plein 94 %) -> portable3 (`restic_portable_cible`) ; `tasks/portable.yml` y pose deja cle, hote et depot.
