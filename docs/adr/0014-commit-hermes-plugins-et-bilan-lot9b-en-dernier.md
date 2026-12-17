# 14. Commit local du rôle hermes_plugins depuis la racine du dépôt, et bilan du lot 9b joué en dernier

- Statut : accepté
- Date : 17/12/2026
- Revoir le : au premier passage d'ansible-pull qui applique ce commit (preuve ci-dessous à lire sur le VPS)
- Focus servi : point 4 (sondes de la charte de nouveau alimentées) et point 5 (zéro maison : aucun ajout maison,
  correction d'une tâche Ansible existante)

## Contexte

Depuis 7a23e01 (ADR 0013), `empire-gitops.service` sort en échec sur le VPS (mesure 13:39 ET). La tâche du rôle
`hermes_plugins` qui commite les fichiers changés dans le dépôt git local qui les porte sort rc 1 sur
`~/empire-ia/vole/evaluateurs-traces/{flow_canari_garde.py,canari_final_kanban.py}` : git répond « The following paths
are ignored by one of your .gitignore files: vole ».

Cause reproduite (git 2.43, même version qu'Ubuntu 24.04 du VPS) : `vole/` est ignoré dans `~/empire-ia`, mais au
moins un de ces fichiers y est **déjà suivi** (ajouté avant la règle ou avec `-f`). `git check-ignore` ne regarde pas
les fichiers suivis : il répond « pas ignoré » et la tâche continue ; `git add -- <fichier>` refuse alors tout chemin
sous un dossier ignoré, même suivi. Pour un fichier non suivi, `check-ignore` voit bien le dossier parent : ce cas-là
n'était pas en cause.

Deuxième effet, plus large : le jeu « modules du lot 9b » finissait par `fail` (Bilan). Le VPS est le seul hôte de ce
jeu ; quand tous les hôtes d'un jeu échouent, Ansible arrête **tout le passage** (essai reproduit avec ansible-core
2.18 : les jeux suivants ne sont pas joués). Le jeu de la tour (Prometheus, Alertmanager, blackbox, Sloth du rôle
verite, prefect_worker, restic), les sondes vérité côté VPS, les jobs Nomad, etc. n'étaient donc plus appliqués. Le
deployment Prefect du canari (même bloc, après la tâche en échec) n'était pas non plus réenregistré : le battement
`garde-final-kanban` ne pouvait pas arriver.

## Décision

1. La tâche de commit travaille depuis la racine du dépôt (`rev-parse --show-toplevel`) sur le chemin relatif :
   fichier suivi : `git add -u` (les règles d'ignore ne s'appliquent pas) ; non suivi et ignoré (lui ou un dossier
   parent, `check-ignore --no-index`) : laissé hors git comme avant ; sinon `git add`. Idempotente : rien de changé,
   rien de commité (essai : deux passages, rc 0, aucun commit au 2e).
2. Le bilan rouge du lot 9b passe dans un dernier jeu `VPS, bilan du lot 9b`. Tout le passage est joué, puis il finit
   rouge en nommant chaque module tombé, comme avant. Rien n'est caché.

## Preuve à lire sur le VPS après ce commit

- `systemctl --user show empire-gitops.service -p ExecMainStatus` : 0.
- `etat/ansible-pull.log` : la tâche « Le changement est commité… » sans `rc=1`, et les jeux Tour et vérité joués.
- Gatus : `garde-final-kanban`, `canari-gatus`, `canari-ntfy`, `slo-alertmanager`, `slo-ntfy`, `slo-eau` relus après
  le passage. Si l'un reste rouge alors que le passage est à 0, sa source est une autre cause, à mesurer à part : ce
  commit ne prétend rien sur lui.

## Hors de ce commit

`gitops-horaire.service` (sortie 3, gitleaks) : `scripts/gitops_exporter.sh` vit dans `~/empire-ia` du VPS, pas dans
ce dépôt, et le nom du fichier fautif n'est que dans le journal du service (`journalctl --user -u gitops-horaire`,
lignes `File:` de gitleaks). Il sera exclu du filtre rsync quand ce nom sera lu ; jamais d'allowlist du secret.
