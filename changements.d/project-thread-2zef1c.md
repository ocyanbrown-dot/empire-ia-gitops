## 17/12 22:00Z : session charte, les PR de Renovate passent la barrière « 0. Issue liée » (FOCUS point 6)

Issue #46. Une PR ouverte par renovate[bot] sur une branche renovate/* n'écrit pas de fragment : son journal est le
tableau de l'issue #2, qu'elle cite par « Refs #2 » (prBodyNotes de renovate.json, PR #53). Le lien à une issue reste
exigé, CHANGEMENTS.md reste interdit. Sans ce changement, chaque PR de Renovate restait rouge et ne fusionnait jamais.
renovate.json : Renovate ne monte plus le Python de la CI (3.12, celui d'Ubuntu 24.04 du VPS). Sa PR #54 le passait à
3.15 et la barrière 1 l'a refusée : ansible-core 2.21 ne démarre pas sous Python 3.15.
Sonde preuve-renovate-tableau : elle cherchait un jeton github_lecture.token absent du VPS, donc elle n'était jamais
déclarée et Renovate restait DÉCIDÉ. Elle lit maintenant le jeton de la coordination (github_token, présent) et vérifie
aussi qu'aucune PR de Renovate n'est ouverte depuis 7 jours ; fiche 98 : sonde_sante et sonde_slo = cette sonde.

## 17/12 21:50Z : session charte, la charte en place pour de bon et Renovate réglé (FOCUS point 4, FOCUS point 6)

Fusionné par la PR #53 : 210 modules décidés sur 210 à fiche complète dans docs/SLO_MODULES.json, Conftest
(policy/registre/fiche.rego) refuse un module décidé sans fiche complète, renovate.json sans attente du lundi et
fusion par Renovate quand les barrières sont vertes.

## 17/12 22:00Z : Renovate ne propose plus une version qui exige un autre Python que celui du VPS (FOCUS point 6)

- PR #54 de Renovate : Molecule refusait `ansible-core==2.22.1` (« Requires-Python >=3.13 »), le VPS et la tour ont Python 3.12.
- renovate.json : `constraints.python = ==3.12` et `constraintsFiltering: strict` (toute dépendance pypi), plus une règle qui garde ansible-core sous 2.22 jusqu'au passage du VPS à Python 3.13.
- renovate.json : `dependencyDashboard` remis en booléen + `dependencyDashboardTitle` (le validateur officiel refusait l'objet). Même titre, même tableau #2.

## 17/12 22:05Z : Renovate ne monte plus sa propre contrainte Python (FOCUS point 6)

- La PR #54 refaite passait `constraints.python` de renovate.json de 3.12 à 3.15.3 : cela aurait annulé la PR #61.
- renovate.json : règle qui coupe la dépendance `python` lue dans renovate.json. Elle bouge avec le VPS, par une PR humaine.

## 17/12 22:25Z : les PR de Renovate ne repartent plus de zéro à chaque fusion sur main (FOCUS point 6)

- Avec la fusion automatique, Renovate refaisait sa branche à chaque nouveau commit sur main (rebaseWhen « auto »),
  ce qui relançait Molecule (environ 10 minutes). Plusieurs sessions fusionnent sur main : ses PR ne finissaient jamais.
- renovate.json : `rebaseWhen: conflicted`. Renovate ne refait sa branche que sur conflit ; il fusionne dès que ses
  barrières sont vertes. La branche valide n'avance qu'après les barrières de main, comme pour toute fusion.
