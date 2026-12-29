## etckeeper (module 17) poussé vers EN SERVICE : preuve de travail sans privilège — FOCUS point 6

Refs #460

etckeeper tourne déjà sur le VPS et la tour (paquet + rôle `etckeeper`, `etckeeper.timer` quotidien), mais le module
restait au niveau 1 : sa fiche visait une sonde `etckeeper-commit` jamais posée, et sa preuve de travail était
`a_poser`. Ce lot pose la preuve et la branche à un objectif Sloth, pour que le module monte à PROBATION EN SERVICE
(4.5, plafond d'un module cadencé) quand la sonde mûrit.

Trouvé en direct (29/12) : `/etc/.git` est en `drwx------ root` sur les deux machines, donc `git -C /etc log`,
`etckeeper unclean` et `etckeeper vcs log` échouent pour un utilisateur ordinaire (rc 128 / rc 1 = refus de lecture,
pas « /etc sale »). La vérification de la fiche était donc impossible sans privilège. Résolu sans sudo : la preuve lit
`systemctl show etckeeper.service -p Result -p ExecMainExitTimestamp` (unité système statique, lisible par tous) et
exige `Result=success` ET un dernier passage de moins de 26 h. C'est bien le TRAVAIL (un commit de /etc daté), pas une
liveness. La déviation et sa raison sont écrites dans `docs/erreurs_connues/gatus_preuves.md` (panne 5).

Changements, calqués sur le module cadencé `atop` :
- `roles/gatus_preuves/templates/preuves.sh.j2` : bloc etckeeper qui pousse les battements `etckeeper-commit-vps`
  (local = VPS) et `etckeeper-commit-tour` (ssh tour) seulement si le test ci-dessus passe.
- `roles/gatus_preuves/templates/50-lot9b.yaml.j2` : deux sondes externes `etckeeper-commit-vps` / `-tour`
  (group `battements`, battement 15 min, comme les sondes preuve-* voisines).
- `slo/etckeeper.yaml` : objectif Sloth `etckeeper-travail` sur le MIN des deux battements (un /etc sans commit frais
  sur l'une OU l'autre machine brûle le budget), calqué sur `slo/atop.yaml`.
- `roles/verite/defaults/main.yml` : `etckeeper` ajouté à `verite_slo` (Sloth charge l'objectif, Gatus pose
  `slo-etckeeper`).
- `docs/SLO_MODULES.json` (fiche 17) : `sli_requete`, `verificateur` et le bloc `preuve` réécrits (preuve par machine,
  `travail` en objectif Sloth `[["etckeeper","etckeeper-travail"]]`, copies 2), fidèles à ce qui est posé.
- `docs/erreurs_connues/gatus_preuves.md` : panne connue 5 (le dépôt /etc en 0700 root).
