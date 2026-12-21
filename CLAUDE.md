# Règles de ce dépôt pour Claude Code

Avant toute chose, lire et appliquer la charte des statuts des modules, source unique :

@docs/FOCUS.md
@docs/RAPPELS.md
@docs/DECISIONS.md
@docs/CHARTE_STATUTS.md

Puis les règles de production d'Ocyan :

@docs/REGLES_PRODUCTION.md

Avant toute question à Ocyan : chercher dans docs/DECISIONS.md. Ce qui y est tranché ne se redemande pas, et un choix
technique se décide sans question ([R-32], limites dans [D-37]).

En bref : personne n'écrit un statut à la main ; « en service » se dit seulement au niveau 5 prouvé,
au format « module : NIVEAU (chiffre mesuré, heure de la mesure) ».

## Agent skills

Skills de Matt Pocock (mattpocock/skills, MIT), la bible de tout le système (Ocyan 18/12 19:25Z, docs/RAPPELS.md [R-14]),
dans `.claude/skills/`, commit figé dans `skills-lock.json`
(Ocyan 18/12 10:03Z, issue #109). Lancer `improve-codebase-architecture` tous les deux ou trois jours.

Skills d'Addy Osmani (addyosmani/agent-skills, MIT, commit figé dans `skills-lock.json`), ajoutés au savoir par Ocyan
18/12 21:21Z (issue #178) : 18 skills dans `.claude/skills` et, pour Hermes, `~/empire-ia/skills/addyosmani`. Pocock d'abord :
sur un même travail, le skill de Matt Pocock passe avant (bible, [R-14]). Les 8 doublons d'Addy ne sont pas installés
(test-driven-development, debugging-and-error-recovery, code-review-and-quality, interview-me, spec-driven-development,
planning-and-task-breakdown, incremental-implementation, using-agent-skills). Addy sert là où Pocock ne couvre rien :
doubt-driven-development, security-and-hardening, observability-and-instrumentation, performance-optimization,
ci-cd-and-automation, shipping-and-launch, deprecation-and-migration, source-driven-development et les autres. Recouvrements
partiels, Pocock d'abord : code-simplification (improve-codebase-architecture), documentation-and-adrs (domain-modeling),
context-engineering (writing-for-agents), idea-refine (grill-me), git-workflow-and-versioning (pr).

### Preuve rouge puis vert (Ocyan 18/12 14:18Z, [F-16])

Tout changement de code commence par `diagnosing-bugs` (une commande qui passe au rouge sur le défaut) puis `tdd` :
un test pytest dans `tests/test_*.py` (outil `charger` de tests/conftest.py) qui échoue sur main, puis le code qui le fait
passer. La barrière 1 (ci/preuve_rouge_vert.py) refuse la PR sans cette preuve. Réécriture sans effet : écrire
« Comportement inchangé » dans le corps de la PR.

### Issue tracker

Issues GitHub de ocyanbrown-dot/empire-ia-gitops, une par tâche, par l'API REST (`gh api`). See `docs/agents/issue-tracker.md`.

### Triage labels

Les cinq étiquettes par défaut (needs-triage, needs-info, ready-for-agent, ready-for-human, wontfix), à côté de `en-cours`,
`session:<nom>` et `question-ocyan`. See `docs/agents/triage-labels.md`.

### Domain docs

Un seul contexte : `GLOSSARY.md` à la racine et `docs/adr/`. See `docs/agents/domain.md`.
