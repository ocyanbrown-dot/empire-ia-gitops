### NFS ~/travail : helper clone-local pour tout git lourd dispatche (FOCUS NFS, racine du peg tour)

## 01/01 ~20:30Z : session Claude — correctif racine NFS (FOCUS point 3, [F-03] : l'eau — chaque machine porte sa part ; le git de flotte ne doit plus peg la tour pendant que les autres nœuds dorment)

Ocyan 01/01 : « Le NFS m'enerve tellement. J'en ai marre. Tu dois t'occuper du NFS. »

Racine mesuree en direct : `~/travail` = export NFS `100.64.0.2:/home/godadmin/travail`, 116 G / 87 %
plein, servi depuis le SSD systeme de la tour. Toute commande/agent dispatche par Nomad sur un autre
nœud fait son git (clone/worktree/fetch) par le reseau vers la tour ; sous charge de flotte, un simple
`git worktree list` gele. La tour s'etouffe a SERVIR le NFS, pas a calculer (reservation CPU equilibree,
`*_hors_nomad=0` partout). C'est la contention NFS que les agents signalent (git stalls for minutes,
stale index.lock).

- `ci/tour/depot-local.sh` : fournit un checkout LOCAL de l'alloc Nomad (`$NOMAD_ALLOC_DIR`/`$TMPDIR`/`/tmp`),
  jamais sous `~/travail` (garde-fou : REFUS + exit 3 si la destination tombe sous `/travail`). Clone depuis
  GitHub (pas le NFS) en profondeur 1 par defaut, ou fetch+checkout si le clone local existe deja. Ecrit le
  chemin local sur stdout : `cd "$(ci/tour/depot-local.sh)"`. Ainsi 15 agents en parallele = zero charge NFS.
- Les agents/commandes de flotte clonent LOCAL via ce helper, construisent, poussent une BRANCHE sur GitHub,
  et ne laissent sur `~/travail` que les petits fichiers relais.
- `tests/test_depot_local.py` : preuve rouge-vert (echoue sur main sans le script), verifie les invariants
  NFS (disque local, refus sous `~/travail`, arret sur erreur, aucune commande git vers `~/travail`).
- Relance horaire corrigee en amont : sa MÉTHODE impose desormais la RÈGLE NFS ABSOLUE (git lourd sur disque
  local, `~/travail` = lecture + relais seulement).
