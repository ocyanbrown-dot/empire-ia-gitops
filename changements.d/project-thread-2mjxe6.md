## 20/12 18:30Z : integration, chaque module se vérifie lui-même dans la CI (FOCUS point 3)

Ocyan 20/12 17:45Z : « Maintenant, chaque module fait sa propre vérification et c'est tout. Aucune grosse vérification,
sauf à la fin d'un gros chapitre. » (issue #668)

- Job « 1. ansible-lint et syntaxe » (nom inchangé) : une étape lit les fichiers changés (git diff contre la base de la PR,
  ou contre le commit d'avant sur main) et ne joue que leurs vérifications : syntaxe et ansible-lint sur les rôles et
  fichiers touchés, promtool et Sloth seulement si roles/verite, slo/, docs/SLO_MODULES.json ou outils/tests_prometheus
  changent, budget bascule seulement pour roles/bascule_glm, lychee et apt seulement si des tâches ou réglages de rôle
  changent. Conftest (charte, règles, preuve rouge puis vert) reste joué à chaque fois : 21 s.
- Grosse vérification de tout le dépôt : workflow_dispatch avec « complet » (coché par défaut), PR étiquetée
  « chapitre », ou PR qui change la barrière elle-même, .ansible-lint, requirements.yml ou ansible.cfg. La relance de
  fusion_auto.yml sur main passe complet=false.
- Pourquoi : mesure de la passe 50657586290 (20/12), promtool 7 min 42 s sur environ 9 min 20 s de job, ansible-lint 33 s.
- docs/RAPPELS.md : règles du 20/12 [R-27] à [R-31] (mode volume, vérification par module, Nomad à 5 serveurs,
  données copiées en continu, paquet officiel répété sur copie jetable) ; tests dans docs/REGLES_TESTS.md.
- Test : tests/test_lint_par_module.py joue le vrai script de choix sur des listes de fichiers (rouge sur main, 8 échecs ;
  vert sur la tête, 9 passés).
