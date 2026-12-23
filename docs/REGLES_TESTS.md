# Chaque règle d'Ocyan et le test qui la vérifie

Ocyan 17/12 18:18Z (décision) : chaque règle de docs/FOCUS.md et de docs/RAPPELS.md a un test en CI, et Conftest
refuse une nouvelle règle sans test. Pourquoi : une règle écrite en texte peut être oubliée par un agent ; une règle
vérifiée par la CI ne peut être brisée par aucun commit.

Comment ça marche (job « 1. ansible-lint et syntaxe », étape `bash ci/verifs.sh conftest`) :
- chaque règle porte un identifiant au début de sa ligne : `[F-NN]` dans FOCUS.md, `[R-NN]` dans RAPPELS.md ;
- `ci/regles/regles.py extraire` lit les règles et ce tableau, puis vérifie que chaque test nommé existe vraiment dans
  le dépôt ; `policy/regles/regles.rego` (Conftest) refuse une règle sans identifiant, un identifiant sans ligne ici,
  une ligne ici sans règle, un test introuvable, un identifiant repris sur deux règles éloignées ;
- `ci/regles/regles.py verifier` joue les tests statiques sur le dépôt ;
- `ci/regles/regles.py fixtures` fabrique pour chaque test un échantillon volontairement fautif (une copie du dépôt
  avec la règle brisée) et la CI exige que le test le refuse : un test qui ne peut pas échouer est rouge.

Catégories :
- **statique** : le test lit le dépôt (fichiers, rôles, site.yml, docs) et refuse le commit qui brise la règle ;
- **exécution** : la règle porte sur ce qui se passe sur les machines ou sur une façon de faire. Elle est liée au
  vérificateur qui existe déjà (sonde Gatus, règle de Prometheus, essai `--tester`) ; la CI vérifie que ce vérificateur
  est bien là et, pour un essai, qu'il passe. Aucun test statique n'est inventé pour elles ;
- **sans test** : aucun vérificateur n'existe dans le dépôt. La CI l'écrit en avertissement à chaque passage.

Références : un nom seul = test de `ci/regles/regles.py` ; `conftest:policy/X` = politique Conftest jouée par
ci/verifs.sh ; `sonde:N` = sonde Gatus N déclarée dans un rôle ; `essai:chemin` = essai `chemin --tester` joué par
ci/verifs.sh ; `motif:chemin:texte` = le vérificateur d'exécution existe dans ce fichier.

## Tableau

| règle | test | catégorie | ce qu'il vérifie |
|---|---|---|---|
| F-00 | `focus_par_lot` | statique | chaque entrée de lot des fragments changements.d/<branche>.md cite « FOCUS point N » ; un lot qui n'en sert aucun ne passe pas |
| F-01 | `conftest:policy/hermes_vps` | statique | dans site.yml, tout jeu qui applique un rôle hermes* vise seulement l'hôte vps |
| F-01 | `motif:roles/hermes_config/tasks/main.yml:claude --cloud` | exécution | la tâche qui prouve que le Claude Code du VPS sait ouvrir une session cloud est en place |
| F-02 | `sonde:squelette` | exécution | la sonde Gatus squelette (etat/squelette.txt) existe |
| F-02 | `essai:roles/production_flux/files/squelette.py` | exécution | squelette.py existe et son essai passe en CI |
| F-02 | `essai:roles/production_flux/files/appels_repetes.py` | exécution | le relevé des appels de modèle répétés passe son essai en CI |
| F-03 | `sonde:eau-vps-sous-25` | exécution | la sonde Gatus eau-vps-sous-25 existe (nom gardé, seuil lu dans eau_plafonds_pct : 55 % depuis le 19/12, [F-18]) |
| F-03 | `sonde:eau-ecart` | exécution | la sonde Gatus de la même part par machine existe |
| F-03 | `motif:roles/verite/templates/regles_verite.yml.j2:record: service_systemd:cpu:coeurs` | exécution | la cause de la charge (CPU de chaque unité systemd et conteneur, lu par cAdvisor) est une règle de Prometheus ; eau_cause.py retiré le 19/12 (oui d'Ocyan) |
| F-03 | `conftest:policy/eau` | statique | partiel : apt update_cache sans cache_valid_time (cause mesurée du VPS à 95 %) est refusé |
| F-04 | `conftest:policy/registre` | statique | aucun statut écrit à la main dans docs/SLO_MODULES.json (charte, règle 0) |
| F-04 | `conftest:policy/slo` | statique | chaque objectif est au format natif de Sloth avec ses alertes page et ticket allumées (fiche complète : policy/registre) |
| F-04 | `charte_vue_par_tous` | statique | AGENTS.md et CLAUDE.md chargent focus, rappels et charte ; hermes_config l'écrit chez les autres agents |
| F-04 | `sonde:charte-chargee` | exécution | dire « en service » sans preuve est une façon de parler : liée à la sonde qui prouve la charte chargée dans Hermes |
| F-05 | `pieces_depot_listees` | statique | aucun nouveau script maison dans roles/*/files ou templates hors de ci/regles/pieces_depot.txt |
| F-05 | `retraits_suivis` | statique | chaque fichier d'unité retiré est suivi dans docs/PIECES_MAISON.md, chaque remplaçant a un nom |
| F-05 | `sonde:zero-maison` | exécution | la sonde Gatus zero-maison existe |
| F-06 | `essai:roles/ansible_pull/files/suivi_pieces.py` | exécution | le suivi des pièces maison lit le niveau du remplaçant dans Prometheus et passe son essai en CI |
| F-06 | `motif:roles/verite/templates/regles_niveaux.yml.j2:empire:modules:par_niveau` | exécution | Prometheus compte les modules à chaque niveau toutes les 30 s, la mesure du chapitre |
| F-07 | `sans test` | sans test | lots lancés en parallèle seulement sans étape d'Ocyan : rien dans le dépôt ne dit quel lot demande une étape |
| F-08 | `focus_par_lot` | statique | chaque entrée de lot des fragments changements.d/<branche>.md cite « FOCUS point N » |
| F-09 | `hermes_charge_focus_rappels` | statique | FOCUS.md puis RAPPELS.md écrits dans SOUL.md de Hermes, sonde charte-chargee comparée à ce texte |
| F-09 | `sonde:charte-chargee` | exécution | la sonde Gatus charte-chargee existe |
| F-10 | `motif:roles/bascule_glm/files/garde_ghost.py:quota Ghost hebdo épuisé` | exécution | un 429 de Ghost est lu « quota », jamais « panne » |
| F-11 | `sans test` | sans test | chaîne Reel : pièces maison remplacées comme ailleurs (corrigé 19/12 17:56Z) ; méthode de travail, aucun fichier ne la dit |
| F-12 | `essai:roles/ansible_pull/files/roles_a_jouer.py` | exécution | seul point encore en vigueur : le rôle touché seul est choisi par roles_a_jouer.py, dont l'essai passe en CI |
| F-13 | `motif:ci/verifs.sh:JAMAIS_TOUT_OK` | exécution | la CI refuse toute unité qui lance site.yml sans le passage rapide ni étiquettes |
| F-14 | `motif:roles/hermes_config/defaults/main.yml:hermes_skills_pocock_dossier` | exécution | Hermes lit les skills de Matt Pocock par skills.external_dirs ; la cadence de improve-codebase-architecture est mesurée par la fiche 366 |
| F-15 | `sonde:journal-prive-charge` | exécution | journal privé de Hermes : hermes_config relit empire-ia-journal à chaque battement et l'écrit dans SOUL.md ; la sonde n'est verte que si SOUL.md porte le dernier commit lu (issue #171) |
| F-18 | `plafonds_eau` | statique | plafonds VPS 55 %, tour et portable Windows 85 %, portables Ubuntu 90 % : les mots d'Ocyan du 18/12 19:23Z (tour, portables) et du 19/12 16:37Z (VPS) sont cités dans FOCUS.md et RAPPELS.md, et roles/eau les porte (eau_plafonds_pct : vps 55, tour 85, portable 85) |
| F-30 | `socle_d_abord` | statique | FOCUS.md garde les mots d'Ocyan du 19/12 19:05Z (socle fondateur avant les modules de production), [F-17] met le socle en tête et le plan de production dit qu'il vient après |
| F-31 | `tour_sans_limite_vps` | statique | FOCUS.md garde les mots d'Ocyan du 19/12 18:37Z ; sur la tour, le passage root n'a pas de CPUQuota (Nice 0, IO best-effort) et le passage utilisateur tourne à Nice 0, poids CPU 100 |
| F-32 | `conftest:policy/docs` | statique | aucun ancien plafond du VPS (« VPS sous 25 % », « VPS sous 30 % », « écart sous 30 points », « $30 max ») écrit hors des mots d'Ocyan entre « » dans docs/*.md, CLAUDE.md et AGENTS.md |
| F-19 | `fondateurs_d_abord` | statique | la liste ordonnée des modules fondateurs (Prometheus, Sloth, Backstage + Tech Insights) est écrite dans FOCUS.md et RAPPELS.md |
| F-20 | `plan_mise_en_service` | statique | FOCUS.md cite docs/PLAN_MISE_EN_SERVICE.md ; le plan garde les fondateurs dans l'ordre de [F-19], ses 4 compteurs maison (objectif 0), ses goulots et les décisions d'Ocyan |
| F-21 | `preuve_chevauche` | statique | FOCUS.md garde les mots d'Ocyan du 18/12 21:24Z (« OUI JE DIS OUI ») et « il repasse en tête » ; le plan dit la décision 1 tranchée |
| F-22 | `rien_de_maison` | statique | partiel : FOCUS.md garde la décision 2 avec les mots d'Ocyan ; le plan garde sa définition du maison (section 6) et le remplaçant des 4 extensions (section 6.5) ; le compte des scripts reste dans `pieces_depot_listees` |
| F-23 | `porte_llm_unique` | statique | FOCUS.md garde la décision 3 avec les mots d'Ocyan (agentgateway devant, LiteLLM derrière) ; le plan la marque tranchée |
| F-24 | `objectif_du_jour` | statique | FOCUS.md garde l'objectif figé 24 heures (l'eau EN SERVICE, charge du VPS répartie), son ordre en 3 étapes, la liste d'attente des remarques et la liste des services à migrer |
| F-25 | `parallele_systeme` | statique | FOCUS.md et RAPPELS.md gardent les mots d'Ocyan du 19/12 02:23Z (fin du 1 par 1, Nomad répartit tout, 0 sur 10) et les plafonds 30/85 ; chaque bloc constraint de nomad/jobs/*.hcl a sa ligne « # contrainte : » ; ci/pannes_connues.py est appelé par ci/molecule_lots.sh |
| R-21 | `parallele_systeme` | statique | même test que [F-25] |
| F-26 | `source_unique` | statique | eau_mesure.py, Sloth (slo/eau.yaml) et la charte lisent machine:cpu_travail:pourcent dans Prometheus ; aucune adresse d'exportateur dans la configuration de l'eau ; alerte MachineSansMesure présente ; mots d'Ocyan du 19/12 03:06Z dans FOCUS.md |
| R-22 | `source_unique` | statique | même test que [F-26] |
| F-25 | `nomad_reserve` | statique | Ocyan 19/12 03:26Z (« Nomad, il devrait être autonome. Puis respecter les limites ») : chaque config de client Nomad a un bloc reserved dont le CPU vient de la puissance mesurée par Nomad x (100 - plafond) % ; les rôles nomad et portable_windows lisent les plafonds dans roles/eau/defaults/main.yml, jamais recopiés |
| F-27 | `hors_nomad_exception` | statique | hors Nomad : socle (RE_SOCLE) ou pièce maison avec l'issue de son remplaçant ; anciennes exceptions officielles dans ci/regles/hors_nomad_reclasses.txt, figée ; mots d'Ocyan du 19/12 03:38Z dans FOCUS.md |
| R-23 | `hors_nomad_exception` | statique | même test que [F-27] |
| R-24 | `charte_v2` | statique | charte v2 : niveau = règle d'enregistrement de Prometheus évaluée toutes les 30 s pour chaque module décidé, chargée par Prometheus ; EN SERVICE seulement par un objectif de Sloth ; aucune preuve vraie par défaut, chaque preuve a son repli illisible ; copies attendues ; aucune preuve par ressemblance de nom (=~) ; installé et démarré par Nomad ou Prometheus, jamais osquery ; remontée sur fenêtre et alerte ModuleDescend ; chaque niveau a sa preuve et son exemple ; le calcul est testé par promtool (outils/tests_prometheus/niveaux.yml) ; règle 11 : EN SERVICE seul arrêt, alerte ModuleSousEnService par module décidé, 1re route d'Alertmanager vers alertmanager-to-github sans continue, issue fermée à la résolution |
| R-25 | `meilleur_du_marche` | statique | RAPPELS.md garde les mots d'Ocyan (19/12 07:04Z) ; chaque fiche au-dessus du numéro 583 a « comparaison_marche » : catégorie, au moins deux concurrents (module, dépôt, étoiles, version) et la raison du choix ; partiel : que le choix soit vraiment le meilleur est jugé à la revue |
| R-27 | `sans test` | sans test | mode volume du 20/12 (le plus de modules en probation, chantiers en parallèle, aucune attente) : rien dans le dépôt ne mesure le nombre de chantiers ni les attentes |
| R-28 | `motif:.github/workflows/barrieres.yml:chapitre` | exécution | le job « 1. ansible-lint et syntaxe » choisit ses vérifications selon les fichiers changés et rejoue tout sur « complet » ou l'étiquette « chapitre » ; le choix est joué par tests/test_lint_par_module.py ; Conftest, regles.py, promtool, Molecule sur main et lychee limités aux fichiers changés (ci/a_verifier.py), joué par tests/test_verif_par_module.py ; le vérificateur changé se teste sur ci/echantillons et *_test.rego, une fiche changée ne rend qu'elle, une base illisible est rouge : tests/test_aucune_relecture_complete.py |
| R-29 | `nomad_serveurs_impair` | statique | groupe nomad_serveurs = VPS, tour, portables 1 à 3 (impair, 5) ; EliteBook (portable_linux) client seulement ; Raft et Serf ouverts au maillage dans ufw ; joué par tests/test_nomad_cinq_serveurs.py |
| R-30 | `sans test` | sans test | Litestream pour SQLite et réplication Postgres de Langfuse et Prefect : pas encore dans le dépôt |
| R-31 | `molecule_couverture` | statique | partiel : la répétition sur copie jetable est la séquence Molecule complète ; paquet officiel et chemins partagés à un seul endroit sont jugés à la revue |
| R-32 | `decision_deja_prise` | statique | aucune ligne du registre réglée dans docs/DECISIONS.md n'est écrite « en attente » dans docs/A_TRANCHER.md ni dans la colonne « Décidé par » ; les deux listes sont les mêmes ; chaque question de A_TRANCHER.md nomme sa limite (paiement, effacement définitif, publication, envoi en son nom, ordinateur personnel, connexion) ; CLAUDE.md charge les décisions ; partiel : une question posée de vive voix par une session n'est pas vue ; joué par tests/test_decision_deja_prise.py |
| R-33 | `sans test` | sans test | hive mind : voir le cluster comme un seul organisme, aucun appareil exclu, rien de homemade ; façon de faire. L'homogénéité des capacités (docker+exec+raw_exec+CNI+maillage sur chaque nœud qui peut la porter) est posée par roles/nomad (nomad_docker sur group_vars/portables_ubuntu.yml) et par R-29 ; le principe lui-même n'a pas de vérificateur dédié. |
| F-28 | `meilleur_du_marche` | statique | même test que [R-25] |
| F-18 | `vps_epargne` | statique | tout job de nomad/jobs est tenu hors du VPS (classe leger) par une contrainte, ou porte « # vps : <raison> » (job lié à la machine elle-même) |
| F-16 | `essai:ci/preuve_rouge_vert.py` | exécution | une PR qui change du code sans test rouge sur main puis vert sur la tête est refusée ; canari de 6 PR fabriquées (tests/test_preuve_rouge_vert.py) |
| R-00 | `hermes_charge_focus_rappels` | statique | RAPPELS.md écrit dans SOUL.md juste après le focus, sonde charte-chargee comparée à ce texte |
| R-00 | `sonde:charte-chargee` | exécution | la sonde Gatus charte-chargee existe |
| R-01 | `retraits_suivis` | statique | chaque retrait est suivi dans docs/PIECES_MAISON.md et suivi_pieces.py tourne après chaque passage |
| R-01 | `motif:roles/ansible_pull/defaults/main.yml:suivi_pieces.py` | exécution | le suivi REMPLACÉE, RÉPOND ou TROU tourne à chaque passage |
| R-02 | `sonde:journal-prive-charge` | exécution | rappel personnel déplacé dans le dépôt privé (RAPPELS_PRIVES.md) ; la sonde dit que SOUL.md porte sa dernière version |
| R-03 | `sonde:journal-prive-charge` | exécution | rappel personnel déplacé dans le dépôt privé (RAPPELS_PRIVES.md) ; la sonde dit que SOUL.md porte sa dernière version |
| R-04 | `motif:ci/verifs.sh:PAUSE_KANBAN_OK` | exécution | tant que le rappel 4 est ouvert, ci/verifs.sh refuse un kanban.max_spawn de Hermes différent de 0 |
| R-05 | `motif:host_vars/tour.yml:ansible_pull_tour_controleur: true` | exécution | la tour est le contrôleur d'Ansible, la charge des passages sort du VPS bridé |
| R-06 | `motif:ci/verifs.sh:JAMAIS_TOUT_OK` | exécution | aucun passage ne rejoue tous les rôles ; roles_a_jouer.py ne rend jamais TOUT |
| R-07 | `motif:ci/verifs.sh:python3 ci/preuve_rouge_vert.py pr` | exécution | même règle que F-16 : une PR de code apporte un test pytest rouge sur main puis vert sur la tête |
| R-08 | `parallele_systeme` | statique | remplacé par [R-21] : même test que [R-21] (tout ce qui est prêt en parallèle) |
| R-09 | `charte_v2` | statique | fait le 19/12 : compte_modules.py retiré, les niveaux sont calculés par Prometheus (même test que [R-24]) |
| R-10 | `eau_nomad_prefect` | statique | un job Nomad qui lance un worker Prefect n'impose pas de machine (ni contrainte de nom ou d'appareil, ni groupe à part) ; la règle est écrite dans FOCUS.md et RAPPELS.md, avec le « parfait » d'Ocyan du 18/12 21:51Z |
| R-12 | `plafonds_eau` | statique | même règle que F-18 (VPS 55 %, tour et portable Windows 85 %, portables Ubuntu 90 %) |
| R-13 | `fondateurs_d_abord` | statique | même règle que F-19 |
| R-11 | `mise_en_service_complete` | statique | la consigne du 18/12 18:54Z est citée dans FOCUS.md ([F-17], qui remplace [F-12]) et RAPPELS.md |
| R-14 | `motif:roles/hermes_config/tasks/main.yml:Skills de Matt Pocock (mattpocock/skills)` | exécution | Hermes reçoit les skills de Matt Pocock à chaque passage du rôle hermes_config ; les sessions les ont dans .claude/skills |
| R-15 | `erreurs_connues` | statique | partiel : la méthode est dans RAPPELS.md et la section 5.1 du plan, le modèle docs/erreurs_connues/MODELE.md existe, et chaque rôle créé après la règle a son docs/erreurs_connues/<rôle>.md ; un module posé dans un rôle existant n'est pas vu |
| R-16 | `niveau_mesure_seulement` | statique | point 1 : aucun niveau ni compte sans le vérificateur indépendant (Sloth, Tech Insights), lecture et heure citées ; le chiffre se lit dans Prometheus (empire:module:niveau) |
| R-16 | `cause_verifiee_seulement` | statique | point 2 : aucune hypothèse envoyée comme cause ; vérifier d'abord (diagnosing-bugs) ou ne rien dire |
| R-16 | `trou_au_plan` | statique | point 3 : le plan a sa section 12 et son tableau des trous (trouvé, preuve, module officiel, étape) ; point 4 renvoie à [R-15] |
| R-17 | `carte_fonctionnalites` | statique | partiel : la règle est dans RAPPELS.md et la section 5.3 du plan, le modèle docs/fonctionnalites/MODELE.md existe, chaque carte a sa version figée, ses sources lues et ses sections, et les 5 premières cartes existent ; l'exhaustivité d'une carte n'est pas vérifiée |
| R-18 | `nomad_par_defaut` | statique | RAPPELS.md garde les mots d'Ocyan (18/12 21:42Z, 21:43Z, 21:44Z) et les quatre points |
| R-18 | `hors_nomad_exception` | statique | tout fichier d'unité systemd (.service, .timer) ou compose posé par un rôle est une exception écrite (catégorie et raison) ou dans la liste figée « à migrer », qui ne peut pas grandir ; partiel : un conteneur lancé par une commande dans une tâche n'est pas vu |
| R-18 | `nomad_reglages` | statique | le rôle nomad impose spread par l'API à chaque passage et réserve le CPU selon les plafonds (lus dans eau_plafonds_pct, [F-26]) depuis la puissance mesurée par Nomad |
| R-18 | `portable_pause` | statique | le portable est dans le groupe « default », réserve son CPU au plafond de 85 %, se met en pause au débranchement (drain -enable) et reprend au rebranchement (drain -disable) sur l'événement 105 ; l'agent n'est plus tué sur batterie |
| R-18 | `workers_prefect_nomad` | statique | point 3 : le job nomad/jobs/prefect-worker.nomad.hcl est de type system (un worker par machine du groupe « default »), écoute la file commun du pool eau, n'est posé que là où le client annonce sa file (meta prefect_file is_set) et n'est soumis que par le play « Jobs Nomad » de site.yml (le rôle nomad ne soumet rien) ; partiel : la preuve d'un travail placé se lit dans Nomad et eau.txt |
| R-19 | `fonctions_payantes` | statique | partiel : la règle garde les mots d'Ocyan du 18/12 21:56Z ; le registre a sa section « Fonctions payantes (open core) » et chaque module du socle et des fondateurs y a sa ligne avec l'édition payante, les fonctions réservées, le remplaçant et la source remplis ; l'exhaustivité de la liste n'est pas vérifiée |
| R-20 | `capa_classe` | statique | RAPPELS.md garde les mots d'Ocyan (18/12 22:24Z) ; chaque erreur de docs/CAPA.md nomme une garde de classe qui existe dans ci/regles/regles.py ; partiel : qu'une garde bloque toute sa classe est jugé à la revue |
| R-20 | `molecule_couverture` | statique | la séquence Molecule est complète (syntax, check, converge, idempotence, verify) et tout rôle est dans molecule/default/lots.json, sauf la liste figée ci/regles/molecule_a_couvrir.txt qui ne peut que descendre |
