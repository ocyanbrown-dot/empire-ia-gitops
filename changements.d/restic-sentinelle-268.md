## 29/12 : #268 restic — sentinelle du battement, flip oscillant → EN SERVICE durable (FOCUS point 6)

Le module 268 (« restic, fichiers sans perte ») sauvegarde bien chaque jour — instantané chiffré, relu, daté,
`restic backup` + `forget --prune` (+ `check` le dimanche) à 0, données protégées — et le travail SLO
`restic-travail` est plein (budget 30 j > 0). Mais `empire:module:niveau{numero="268"}` OSCILLAIT. Vérifié en
direct : la série `gatus_results_endpoint_success{name="sauvegarde-restic"}` n'était présente que ~10 min/jour
(47 échantillons/24 h contre 2467 pour un battement fréquent, présence à 09:30, 09:40 et rien jusqu'au soir).
Cause : la sauvegarde ne pousse le battement qu'une fois par jour (04:20), or Gatus oublie la métrique en mémoire
à chaque rechargement de conf.d ; entre deux sauvegardes la série disparaît, la fiche 268 devient illisible et le
niveau retombe. Ce n'était pas un défaut de sauvegarde mais de VISIBILITÉ du battement.

Correctif, aucune pièce maison, aucun signal truqué : une sentinelle (`restic-sentinelle.sh` + `.service` +
`.timer`, toutes les 5 min) pousse l'état RÉEL pour que la série reste continûment présente. Vérité stricte : vert
UNIQUEMENT si la dernière exécution de `restic-sauvegarde.service` a réussi (Result=success, code 0, un instantané
neuf vérifié par la sauvegarde elle-même) il y a moins de 26 h — lu dans l'état systemd LOCAL
(`systemctl --user show`), AUCUN accès réseau ni au dépôt. Elle passe rouge dès qu'une sauvegarde échoue (plus tôt
que le battement 26 h de Gatus) et reste rouge tant qu'aucune copie récente confirmée n'existe : un vrai
dead-man's-switch, pas un câblage vert.

Pas de régression au déploiement : la sauvegarde du jour (09:20 UTC) donne déjà un horodatage frais, donc la
sentinelle pousse vrai dès sa première exécution. Aucune fiche, aucun SLO, aucune conf Gatus touchés : la série
intermittente devient simplement continue. Réversible : désactiver `restic-sentinelle.timer` → retour au battement
quotidien seul, la sauvegarde étant strictement inchangée.

Zéro-maison : la sentinelle est de la glue de monitoring, pas un module à remplacer. Aucun module officiel ne fournit
un dead-man's-switch systemd lisant l'état local d'une autre unité utilisateur de la MÊME machine (un job Nomad ne le
peut pas) ; `restic-sentinelle.sh.j2` est donc inscrit dans `ci/regles/pieces_depot.txt` et les deux unités dans
`ci/regles/hors_nomad_exceptions.txt` (catégorie maison, #786), comme la sauvegarde restic elle-même. Base d'erreurs
connues du rôle remplie ([R-15], `docs/erreurs_connues/restic_sauvegarde.md`).

Preuve rouge-vert : `tests/test_restic_sentinelle.py` (4 cas — fraîche→vrai, trop vieille→faux, échec→faux tout de
suite, jamais exécutée→faux), rouge sur main (le gabarit n'existe pas) et vert sur la tête.
