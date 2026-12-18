# Règles de ce dépôt pour Claude Code

Avant toute chose, lire et appliquer la charte des statuts des modules, source unique :

@docs/FOCUS.md
@docs/RAPPELS.md
@docs/CHARTE_STATUTS.md

Puis les règles de production d'Ocyan :

@docs/REGLES_PRODUCTION.md

En bref : personne n'écrit un statut à la main ; « en service » se dit seulement au niveau 5 prouvé,
au format « module : NIVEAU (chiffre mesuré, heure de la mesure) ».

## Agent skills

Skills de Matt Pocock (mattpocock/skills, MIT) dans `.claude/skills/`, commit figé dans `skills-lock.json`
(Ocyan 18/12 10:03Z, issue #109). Lancer `improve-codebase-architecture` tous les deux ou trois jours.

### Issue tracker

Issues GitHub de ocyanbrown-dot/empire-ia-gitops, une par tâche, par l'API REST (`gh api`). See `docs/agents/issue-tracker.md`.

### Triage labels

Les cinq étiquettes par défaut (needs-triage, needs-info, ready-for-agent, ready-for-human, wontfix), à côté de `en-cours`,
`session:<nom>` et `question-ocyan`. See `docs/agents/triage-labels.md`.

### Domain docs

Un seul contexte : `GLOSSARY.md` à la racine et `docs/adr/`. See `docs/agents/domain.md`.
