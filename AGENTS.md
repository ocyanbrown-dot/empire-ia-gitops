# Règles de ce dépôt pour tous les agents

À lire avant toute chose : docs/FOCUS.md (le focus d'Ocyan, dans l'ordre), docs/RAPPELS.md (ce qu'Ocyan a
demandé de se rappeler), docs/DECISIONS.md (ce qu'il a déjà tranché : ne jamais le redemander, [R-32]), docs/CHARTE_STATUTS.md (charte des statuts),
puis docs/REGLES_PRODUCTION.md (règles de production d'Ocyan).

En bref : personne n'écrit un statut à la main ; le niveau est calculé par le vérificateur
(Prometheus, empire:module:niveau, recalculé toutes les 30 s). « En service » se dit seulement au niveau 5 prouvé, au format
« module : NIVEAU (chiffre mesuré, heure de la mesure) ». Interdit sans preuve de niveau 5 lue à l'instant :
« en service », « ça marche », « c'est fait », « noté ».

Skills de Matt Pocock (mattpocock/skills), bible de tout le système (Ocyan 18/12 19:25Z, docs/RAPPELS.md [R-14]) : `.claude/skills/` du dépôt et, pour Hermes, `~/empire-ia/skills/mattpocock`
(réglage skills.external_dirs). Le bloc « Agent skills » de CLAUDE.md dit comment ils lisent les issues et le glossaire.

Skills d'Addy Osmani (addyosmani/agent-skills, MIT, commit figé dans `skills-lock.json`), ajoutés au savoir par Ocyan
18/12 21:21Z (issue #178) : 18 skills dans `.claude/skills` et, pour Hermes, `~/empire-ia/skills/addyosmani`. Pocock d'abord :
sur un même travail, le skill de Matt Pocock passe avant (bible, [R-14]). Les 8 doublons d'Addy ne sont pas installés
(test-driven-development, debugging-and-error-recovery, code-review-and-quality, interview-me, spec-driven-development,
planning-and-task-breakdown, incremental-implementation, using-agent-skills). Addy sert là où Pocock ne couvre rien :
doubt-driven-development, security-and-hardening, observability-and-instrumentation, performance-optimization,
ci-cd-and-automation, shipping-and-launch, deprecation-and-migration, source-driven-development et les autres. Recouvrements
partiels, Pocock d'abord : code-simplification (improve-codebase-architecture), documentation-and-adrs (domain-modeling),
context-engineering (writing-for-agents), idea-refine (grill-me), git-workflow-and-versioning (pr).
