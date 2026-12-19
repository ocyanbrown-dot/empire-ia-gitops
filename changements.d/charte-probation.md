## 19/12 21:17Z : session Claude, charte : niveau PROBATION EN SERVICE (FOCUS point 4)

Décision d'Ocyan 19/12 16:05 ET : « on le classe comme terminé parce que le résultat va venir plus tard » (issue #238).

- roles/verite/templates/regles_niveaux.yml.j2 : empire:module:niveau vaut 4.5 (PROBATION EN SERVICE) quand les
  preuves 2 à 4 et la preuve 5 (objectif de Sloth « travail » et canari) sont vertes en ce moment, sans la fenêtre
  stable (R6). Il monte seul à 5 après une fenêtre verte ; une preuve rouge le ramène au niveau prouvé d'avant au même
  cycle (ModuleDescend). empire:modules:par_niveau{niveau="4.5"} ajouté ; ModuleSousEnService passe à `< 4.5` (la
  probation compte comme terminé, la session passe au module suivant).
- docs/CHARTE_STATUTS.md : définition, preuve et exemple du niveau ; règles 6 et 11 mises à jour.
- outils/tests_prometheus/niveaux.yml : remontée 4 → 4.5 → 5 (jamais 5 avant une heure verte, aucune issue en
  probation) et probation → RÉPOND au même cycle quand le budget d'erreur s'épuise (DÉGRADÉ, ModuleDescend).
- ci/regles/regles.py (charte_v2, règle 11) : seuil 4.5 attendu dans ModuleSousEnService.
- tests/test_charte_probation.py : rouge sur main (aucun terme 4.5, « < 5 » accepté, suivi_pieces lit 4.5 comme RÉPOND),
  vert sur la tête.
- roles/verite/templates/garde_derive.txt.j2 et roles/ansible_pull/files/suivi_pieces.py : le niveau 4.5 est nommé
  (avant : clé « 4.5 » inconnue, la tâche garde_derive échouait ; suivi_pieces arrondissait 4.5 à RÉPOND).
- site.yml (play « Tour, rôles liés au VPS ») : `apply: tags` sur l'inclusion de langfuse_tour/decouverte.yml. Constat
  du 19/12 21:29Z : avec `--tags verite`, le rôle était inclus mais ses tâches sautées ; les clés du canari étaient
  vides, verite retirait le job canari-langfuse de Prometheus et Langfuse (34) tombait de 5 à 4 (preuve 5c illisible).
  Job rendu au déploiement de 21:34Z.
