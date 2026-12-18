# Règles de ce dépôt pour tous les agents

À lire avant toute chose : docs/FOCUS.md (le focus d'Ocyan, dans l'ordre), docs/RAPPELS.md (ce qu'Ocyan a
demandé de se rappeler), docs/CHARTE_STATUTS.md (charte des statuts),
puis docs/REGLES_PRODUCTION.md (règles de production d'Ocyan).

En bref : personne n'écrit un statut à la main ; le niveau est calculé par le vérificateur
(etat/vrai_compte.txt). « En service » se dit seulement au niveau 5 prouvé, au format
« module : NIVEAU (chiffre mesuré, heure de la mesure) ». Interdit sans preuve de niveau 5 lue à l'instant :
« en service », « ça marche », « c'est fait », « noté ».

Skills de Matt Pocock (mattpocock/skills), bible de tout le système (Ocyan 18/12 19:25Z, docs/RAPPELS.md [R-12]) : `.claude/skills/` du dépôt et, pour Hermes, `~/empire-ia/skills/mattpocock`
(réglage skills.external_dirs). Le bloc « Agent skills » de CLAUDE.md dit comment ils lisent les issues et le glossaire.
