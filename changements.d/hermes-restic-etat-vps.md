## restic (268) : plus de faux rouge pendant la copie portable (#480, #1095) — FOCUS point 6

Le 01/01 à partir de 22:35Z, `sauvegarde-restic` était rouge alors que l'instantané VPS de 22:29Z avait réussi. La copie
vers portable1 (#1076) tourne dans la même unité, et la sentinelle lisait `ExecMainExitTimestamp`, vide tant que l'unité
tourne. Le module 268 est descendu sans panne de sauvegarde, et cela se serait répété à chaque copie quotidienne en cours.

`restic-sauvegarde.sh` note maintenant le résultat VPS dans `~/.cache/empire/restic-vps.etat` (date de l'instantané
confirmé, 0 après un échec) avant de lancer la copie portable ; la sentinelle le lit d'abord. Un échec, une unité tuée
ou un instantané de plus de 26 h restent rouges. Le fichier apparaît à la sauvegarde qui suit la pose ; d'ici là,
l'ancienne lecture sert. Test : `tests/test_restic_etat_vps.py`.

Retour : annuler ce commit.
