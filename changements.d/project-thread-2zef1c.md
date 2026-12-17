## 17/12 22:00Z : session charte, les PR de Renovate passent la barrière « 0. Issue liée » (FOCUS point 6)

Issue #46. Une PR ouverte par renovate[bot] sur une branche renovate/* n'écrit pas de fragment : son journal est le
tableau de l'issue #2, qu'elle cite par « Refs #2 » (prBodyNotes de renovate.json, PR #53). Le lien à une issue reste
exigé, CHANGEMENTS.md reste interdit. Sans ce changement, chaque PR de Renovate restait rouge et ne fusionnait jamais.

## 17/12 21:50Z : session charte, la charte en place pour de bon et Renovate réglé (FOCUS point 4, FOCUS point 6)

Fusionné par la PR #53 : 210 modules décidés sur 210 à fiche complète dans docs/SLO_MODULES.json, Conftest
(policy/registre/fiche.rego) refuse un module décidé sans fiche complète, renovate.json sans attente du lundi et
fusion par Renovate quand les barrières sont vertes.
