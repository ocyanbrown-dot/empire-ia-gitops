## 31/12 : #173 Montage MPT — le script de la sonde canari a enfin une source GitOps (FOCUS point 6)

Suite de #173 (#977, #984, #985). En déployant #984/#985 j'ai découvert que **#173 était le seul canari sans tâche
jeton** : son job `canari-montage-mpt` lit son script ET son jeton Gatus dans la variable Nomad
`nomad/jobs/canari-montage-mpt` (le gabarit d'un job Nomad ne lit aucun fichier de l'hôte, hashicorp/nomad #11902), mais
**aucune tâche Ansible ne posait cette variable**. Le script n'y vivait que **posé à la main** — non reproductible, et
perdu si la variable disparaît (GC, reconstruction du cluster). C'est du câblage, pas du GitOps.

**Cause racine corrigée** : nouvelle tâche `taches/mpt_canari_jeton.yml` (même modèle éprouvé que
`taches/gatus_fonctions.yml`) qui pose, **seulement si elle a changé**, `Items: {script, GATUS_TOKEN}` dans
`nomad/jobs/canari-montage-mpt` — le `script` lu depuis `roles/verite/files/mpt_canari.py` (source unique = le dépôt), le
`GATUS_TOKEN` lu sur le VPS (`~/.config/empire/gatus.env`, jamais dans Git, jamais affiché ; identique à celui des autres
canaris). Importée dans le play « Jobs Nomad » à côté des jetons conftest/lychee/uv/ansible-lint.

- **Zéro perturbation** : le jeton posé est exactement celui déjà en place (vérifié : même empreinte pour montage,
  conftest, lychee et le fichier VPS) ; le script posé est le dépôt-vérité actuel. La variable n'est réécrite que si elle
  diffère.
- Désormais le reconciliateur **maintient** le script du canari #173 comme tous les autres : plus de pose à la main.
- `tags: [molecule-notest]` comme les jetons frères (hors lot Molecule).

Reste un chantier séparé (à part, moteur central à fort rayon de souffle) : `roles_a_jouer.py` ne rejoue pas encore le
play « Jobs Nomad » quand SEUL un script de canari change (sans son `.hcl`) — vrai pour tous les canaris, pas que #173.

Réversible : une tâche + une ligne d'import ; aucune donnée touchée.

Refs #342
