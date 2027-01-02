# Sauvegardes restic zéro-perte (VPS + portable) et visibilité Prometheus (FOCUS point 5)

## 01/01 : sauvegardes-restic, restic prouvé zéro-perte et rendu visible dans Prometheus (FOCUS point 5)

Refs #1127.

[F-05] « zéro maison, mais jamais retiré sans suite » : le rôle `restic_sauvegarde` (qui a remplacé la pièce maison
`backup-mirror.sh` le 17/12) est durci et rendu lisible, sans nouvelle pièce maison.

Preuve zéro-perte (en direct, 01/01) : restauration d'un fichier depuis CHACUN des deux dépôts, sha256 identique au
vivant — dépôt VPS (sftp 100.64.0.1) ET dépôt portable1 (sftp 100.64.0.4, #601). Les deux sondes `sauvegarde/*` sont
vertes (sentinelle toutes les 5 min, fenêtre 26 h).

Visibilité Prometheus (Ocyan « rien d'invisible ») : jusqu'ici `{__name__=~".*restic.*"}` était VIDE ; la fraîcheur ne
passait que par le battement Gatus. La sentinelle (écrivain unique, déjà là) écrit désormais EN PLACE un fichier
textfile node_exporter `empire_restic.prom`, pré-créé par le rôle `node_exporter` et possédé par l'utilisateur (aucun
sudo, jamais d'écriture dans le dossier root — même schéma que `empire_veilleur.prom`). Il porte, pour les DEUX dépôts
(vps, portable) : `restic_derniere_sauvegarde_timestamp{hote,depot}` (epoch du dernier instantané confirmé, d'où
l'âge = `time() - valeur`) et `restic_instantanes_total{hote,depot}`. Les scripts de sauvegarde déposent le nombre
d'instantanés (cache utilisateur) ; la sentinelle ne fait aucun accès réseau. Prouvé en direct sur le Prometheus de la
tour : `restic_instantanes_total{depot="vps"}=9`, `{depot="portable"}=1`.

Any-to-any (#601) : la copie de la tour ne vit pas QUE sur le VPS ; `restic_portable_cible` vise n'importe quel
portable (défaut portable1), la copie est additive et découplée (un portable hors ligne ne fait jamais tomber 268).

Changements :
- `roles/restic_sauvegarde/templates/restic-sentinelle.sh.j2` : écrit le fichier textfile (4 séries, 2 dépôts), EN
  PLACE (`>`), gardé par `[ -w ]` (inerte tant que node_exporter n'a pas pré-créé le fichier). Best-effort : n'altère
  jamais les battements Gatus.
- `roles/restic_sauvegarde/templates/restic-sauvegarde.sh.j2` et `restic-copie-portable.sh.j2` : déposent le nombre
  d'instantanés de chaque dépôt dans le cache utilisateur (best-effort, jamais le résultat de la sauvegarde).
- `roles/restic_sauvegarde/defaults/main.yml` : `restic_textfile`, `restic_nb_vps`, `restic_nb_portable`.
- `roles/node_exporter/tasks/main.yml` : `empire_restic.prom` ajouté à la liste des fichiers pré-créés possédés par
  l'utilisateur (comme trivy, trufflehog, veilleur).
- Preuve rouge/vert ([F-16]) : `tests/test_restic_textfile.py` (la sentinelle remplit le textfile pour les deux
  dépôts ; node_exporter pré-crée le fichier ; defaults déclare les variables) — rouge sur main, vert sur la tête.
  VARS mises à jour dans `tests/test_restic_sentinelle.py` et `tests/test_restic_portable.py` (rendu StrictUndefined).
- `docs/erreurs_connues/restic_sauvegarde.md` et `docs/erreurs_connues/node_exporter.md` : une ligne chacun [R-15].

Geste d'Ocyan : aucun. La re-convergence est automatique (le pull local de la tour pré-crée le fichier via
`node_exporter` ; le play VPS→tour rejoue `restic_sauvegarde`).
