# Audit de Claude Duet vers Hermes (issue #168)

FOCUS point 4 (la charte et les règles comprises et appliquées par tous) et point 6 (tous les modules au registre).

- docs/REGLES_PRODUCTION.md : les règles système d'Ocyan absentes de Hermes ou déformées, retrouvées dans tout Claude Duet
  (canal, fils, mémoire), avec ses mots et la date. Corrigés en place : plafonds de CPU de l'eau (18/12 19:23Z), toutes
  les fonctions ON sauf bonne raison écrite (18/12 18:13Z), les quatre usages de GLM.
- docs/RAPPELS.md : [R-12] les skills de Matt Pocock sont la bible de tout le système (18/12 19:25Z), testé par
  docs/REGLES_TESTS.md ; [R-08] dit que son ordre est remplacé par [R-11]. CLAUDE.md et AGENTS.md le disent aussi.
- docs/SLO_MODULES.json : 215 modules nommés dans Claude Duet et absents du registre, inscrits avec la décision d'Ocyan
  telle quelle : 61 « approuvé, fiche à écrire » (ses mots dans decide_par), 141 « non décidé », 13 « écarté ».
