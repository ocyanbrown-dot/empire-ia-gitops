## Réconciliation root débloquée : garde check-mode sur headscale cle.yml — FOCUS point 3

(l'eau : passage root du VPS débloqué, dépôt==live converge seul ; cf. bpftune-sans-openrc.md.)

`roles/headscale_serveur/tasks/cle.yml` : la tâche `copy` « Clé neuve écrite sur le VPS (600) »
templait `from_json(headscale_cle_neuve.stdout)` alors que la tâche `command` qui produit ce stdout
n'a pas `check_mode: false` et est donc sautée en `--check`. Résultat : `from_json('')` plantait
chaque essai à blanc du passage root, qui n'appliquait donc rien, et la minuterie
`empire-gitops-racine.timer` ne pouvait pas se réactiver → auto-réconciliation root coupée sur toute
la flotte depuis l'expiration de la clé de maillage le 13/12.

Correctif : garde `when` sur la copy (écrire seulement si stdout non vide). En `--check` la copy est
sautée proprement ; en passage réel le command tourne, stdout est plein, comportement inchangé.
Essai à blanc `--tags root --check --limit vps` repassé propre (`failed=0 ignored=0`).

Refs #919.
