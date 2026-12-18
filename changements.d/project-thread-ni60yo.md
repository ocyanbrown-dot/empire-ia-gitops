# Audit de Claude Duet vers Hermes (issue #168)

FOCUS point 4 (la charte et les règles comprises et appliquées par tous) et point 6 (tous les modules au registre).

- docs/REGLES_PRODUCTION.md : les règles système d'Ocyan absentes de Hermes ou déformées, retrouvées dans tout Claude Duet
  (canal, fils, mémoire), avec ses mots et la date. Corrigés en place : plafonds de CPU de l'eau (18/12 19:23Z), toutes
  les fonctions ON sauf bonne raison écrite (18/12 18:13Z), les quatre usages de GLM.
- docs/RAPPELS.md : [R-14] les skills de Matt Pocock sont la bible de tout le système (18/12 19:25Z), testé par
  docs/REGLES_TESTS.md ; [R-08] dit que son ordre est remplacé par [R-11]. CLAUDE.md et AGENTS.md le disent aussi.
- docs/SLO_MODULES.json : 215 modules nommés dans Claude Duet et absents du registre, inscrits avec la décision d'Ocyan
  telle quelle : 61 « approuvé, fiche à écrire » (ses mots dans decide_par), 141 « non décidé », 13 « écarté ».

# Le personnel d'Ocyan sort du dépôt public, Hermes le charge du dépôt privé (issue #171)

FOCUS point 4 (les règles comprises et appliquées par tous, Hermes compris) et [F-15] (le personnel ne va jamais dans
ce dépôt public).

- docs/RAPPELS.md : [R-02] et [R-03] gardent leur numéro ; leur texte est dans empire-ia-journal, RAPPELS_PRIVES.md.
- docs/REGLES_PRODUCTION.md : les deux sections Production vont dans empire-ia-journal, PREFERENCES_OCYAN.md.
- roles/hermes_config : à chaque battement, le VPS relit empire-ia-journal (jeton passé en en-tête, jamais sur le disque)
  et écrit PREFERENCES_OCYAN.md et RAPPELS_PRIVES.md dans SOUL.md avec le commit lu ; sonde Gatus journal-prive-charge.
- Test rouge puis vert : tests/test_journal_prive.py (3 échecs sur main, 3 succès sur la tête).
- docs/SLO_MODULES.json : Backstage Tech Insights (227) prend la décision d'Ocyan du 18/12 18:13Z, « approuvé, fiche à
  écrire » ; sa fiche suit l'ordre des fondateurs ([F-19]).

## Skills d'Addy Osmani et notes de la vidéo « Pocock vs Pstack vs Osmani » dans le savoir d'Hermes (issue #178)

FOCUS point 5 (modules officiels) et [F-14]. Ocyan 18/12 21:21Z : « here's more to add to the knowloedge foundation:
https://github.com/addyosmani/agent-skills + extract this transcript ». 18 skills d'addyosmani/agent-skills (MIT,
commit 57d90c8, version 0.6.19) copiés par l'outil officiel vercel-labs/skills 1.10.1 dans `.claude/skills`, figés
dans `skills-lock.json`. Les 8 doublons d'un skill de Matt Pocock restent dehors : Pocock d'abord ([R-14]). hermes_config
copie chaque paquet dans son dossier (`~/empire-ia/skills/mattpocock`, `~/empire-ia/skills/addyosmani`) d'après
`skills-lock.json` et les déclare dans `skills.external_dirs`. Les notes de la vidéo sont dans le dépôt privé
empire-ia-journal (savoir/), et `savoir/INDEX.md` entre dans SOUL.md à chaque battement. Registre 431 : de « écarté »
(16/12) à « approuvé, fiche à écrire ». Preuve rouge puis vert : tests/test_skills_addy.py.

## [R-16] Exterminer le cycle « annoncer, puis corriger » (issue #181)

FOCUS point 4 (la charte comprise et appliquée par tous). Ocyan 18/12 21:31Z : « J'ai trouvé ce qui tue notre système …
cela doit être exterminé pour de bon ». Règle [R-16] dans docs/RAPPELS.md (SOUL.md de Hermes, CLAUDE.md des sessions),
quatre points, trois tests statiques avec leur échantillon fautif en CI (ci/regles/regles.py) : niveau mesuré
seulement, cause vérifiée seulement, trou au plan (section 12 du plan, tableau des trous) ; pannes connues d'abord
renvoie à [R-15], déjà écrite par la session GitOps. Preuve rouge puis vert : tests/test_regle_r16.py.
