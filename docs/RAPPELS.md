# RAPPELS d'Ocyan (ce qu'il a dit de « se rappeler »)

[R-00] Ocyan 17/12 15:41 UTC : « quand je dis rappelle toi en note sur le surtout dans hermes directement. pcq ici ta mémoire
se compresse. quand on le note ça ça se compresse pas ».

[R-00] Règle : chaque « rappelle-toi » d'Ocyan s'ajoute ici, par commit, avec la date et ses mots. Ce fichier est chargé dans
SOUL.md de Hermes à chaque passage d'ansible-pull, juste après le focus (docs/FOCUS.md). La sonde Gatus charte-chargee
n'est verte que si SOUL.md contient la dernière version de ce fichier. Un rappel se retire seulement quand Ocyan le dit
ou quand il est fait (la ligne dit alors « fait le JJ/MM » et la preuve).

1. [R-01] **17/12, pièces maison retirées.** Ses mots : « il faudra éventuellement regarder chaque module homemade qui a été
   supprimé pour voir si un module l'a bel et bien remplacé ou non. rappelle toi en. » Suivi automatique à chaque
   passage : etat/pieces_maison_suivi.md (verdict REMPLACÉE seulement si le remplaçant est EN SERVICE selon la charte,
   sinon RÉPOND ou TROU). Chaque TROU devient un lot (docs/FOCUS.md, point 5).
2. [R-02] **16/12, rappel personnel (famille), dans le dépôt privé.** Son texte, avec ses mots, est dans
   empire-ia-journal, RAPPELS_PRIVES.md (déplacé le 18/12 20:05Z, issue #171 : rien de personnel dans ce dépôt
   public). hermes_config l'écrit dans SOUL.md à chaque battement ; sonde Gatus journal-prive-charge.
3. [R-03] **17/12, rappel personnel (un service qu'il paie), dans le dépôt privé.** Même endroit et même chargement
   que [R-02] : empire-ia-journal, RAPPELS_PRIVES.md, écrit dans SOUL.md, sonde journal-prive-charge.
4. [R-04] **17/12 18:53 UTC, lancement de sessions par Hermes en pause.** Ses mots, en réponse à la proposition de ne mettre en
   pause que ce lancement : « oui il fait chier ce qu'on essaye de faire. comment le faire arrêter? ». Hermes ne lance
   plus aucune nouvelle session (ouvriers du kanban, qui partaient en claude --cloud) jusqu'à : tous les modules EN
   SERVICE (Prometheus, empire:modules:par_niveau). Réglage : `kanban.max_spawn: 0` dans roles/hermes_config/defaults/main.yml (pause
   officielle du répartiteur kanban, relue à chaque passage). Le reste de Hermes tourne : passerelle, voie Claude/GLM,
   cron, règles chargées. Pendant la pause, Hermes ne lance pas non plus `claude --cloud` lui-même : il écrit la carte
   et la laisse au todo. 2e réglage, pour les tâches cron qui lançaient elles-mêmes (heartbeat-ame, approfondissement) :
   `approvals.deny` bloque `*claude*--cloud*` et `*claude-tache*lancer*`, avant tout mode d'approbation. Relance :
   remplacer `max_spawn: 0` par `max_spawn: 1` et la liste `deny` par `deny: []`, par commit, et marquer ce rappel
   « fait le JJ/MM ». Essai CI : ci/verifs.sh refuse un commit qui relance sans retirer ce rappel.
5. [R-05] **18/12, le VPS bridé par Hostinger.** Le VPS srv1928513 est bridé par Hostinger quand ses crédits CPU sont
   vides : plafond d'environ 30 % de ses 2 cœurs, vol de CPU (steal) mesuré à 69 % le 18/12 de 01:00 à 01:30 ET
   (etat/eau_cause_vps.txt). Les crédits ne remontent que si la demande baisse. Ocyan le sait déjà (18/12 06:35Z « On le
   sait déja ») : ne jamais le lui présenter comme une nouvelle. Remède : sortir la charge du VPS (la tour contrôleur
   d'Ansible, host_vars/tour.yml, puis l'eau).
6. [R-06] **18/12, plus jamais de relecture de tous les modules.** Ocyan 18/12 07:53Z : « Plus de relecture de tous les
   modules. C'est terminé ». Aucun passage ne rejoue tous les rôles : ni passage complet, ni premier passage complet de
   la tour, ni contrôle de dérive nocturne. Chaque commit joue seulement les rôles que ses chemins touchent
   (roles_a_jouer.py), à partir du commit de référence gitops_reference_depart (group_vars/all.yml) quand aucun
   passage n'est encore noté. Un en-tête de site.yml touché ne rejoue rien. ci/verifs.sh (jamais_tout) refuse toute
   unité qui lance site.yml sans -e gitops_passage=rapide ni --tags.
7. [R-07] **18/12, test qui échoue d'abord, plus de « ça part, on verra ».** Ocyan 18/12 14:14Z : « ce qui a tout cassé,
   mon système, c'est la manière de travailler … On répare à l'infini … je sais pas le nombre de fois que tu m'as dit
   « Ok, ça part, on va voir le résultat ». Peut-être une 50aine de fois. » Méthode (mattpocock/skills, tdd et
   diagnosing-bugs, étoiles non revérifiées) : chaque changement commence par un test qui échoue et montre le défaut
   (rouge), puis le correctif, puis le même test vert. Le message de la PR cite le test rouge puis le test vert. Aucun
   lancement sans test qui dit d'avance ce qui doit changer. Barrière en CI : ci/preuve_rouge_vert.py ([F-16]).
8. [R-08] **18/12, une seule pièce à la fois : l'eau jusqu'à EN SERVICE.** (Remplacé par [R-21] le 19/12 02:23Z.) Ocyan 18/12 14:25Z : « j'interdis de lancer
   plusieurs modules en même temps tant que l'eau est pas réellement opérationnelle, réellement en service … Mon
   portable est prêt à avoir de la charge CPU … tout ce qui nous limite d'avancer plus vite, c'est le bordel de CPU. »
   Seule exception : une dépendance directe de l'eau. La preuve EN SERVICE de l'eau se lit dans les alertes de brûlure
   de budget générées par Sloth pour le SLO eau dans Prometheus (fenêtre courte), jamais dans une moyenne sur 30 jours
   ni dans une sonde Gatus verte seule. Le portable et la tour doivent prendre de la charge, mesurée. Ensuite le
   squelette.
   L'ordre « l'eau puis le squelette » est remplacé le 18/12 18:54Z par [R-11] ; une seule pièce à la fois reste.
9. [R-09] **18/12, compteur des niveaux faux, à traiter juste après l'eau.** Ocyan 18/12 14:21Z : « Donc mitogène n'est
   pas en service??? » et 14:25Z : « rien de maison tolérée. La moyenne sur 30 jours. » Défaut constaté :
   compte_modules.py (pièce maison) donne EN SERVICE dès que la sonde Gatus du SLO est verte, sans comparer la mesure
   au seuil de la fiche (ansible-pull EN SERVICE avec 20 % d'erreurs sur 5 min pour un budget de 1 %), et Mitogen
   reste DÉCIDÉ parce que sa fiche le cherche au mauvais endroit. Remplacement prévu après l'eau : alertes de brûlure
   Sloth dans Prometheus pour la condition « SLO tenu », Backstage Tech Insights comme calculateur des niveaux.
   compte_modules.py n'est pas supprimé tant que le remplaçant ne fait pas le travail. Fait le 19/12 : Prometheus
   calcule les niveaux (empire:module:niveau), compte_modules.py retiré sur le oui d'Ocyan 17:47Z (PR 580).
10. [R-10] **18/12, la règle de l'eau.**
   l'eau = Nomad (répartition de charge) ; Prefect = orchestration.
   Ocyan 18/12 18:15Z : « Juste à dire que l'eau, c'est nomade. » et 18:16Z : « Non, t'es trop extrémiste. Mais ce
   que j'appelais low [l'eau], c'était le module qui fait en sorte que la charge se répartit sur tous les appareils … Mais prefect, c'est bien aussi. »
   Nomad décide où tourne le travail (le plus de place libre) ; Prefect garde les étapes, les horaires, les reprises et
   le cache. Nomad ne remplace pas Prefect. Les workers Prefect tournent comme jobs Nomad, sans machine imposée (Ocyan
   18/12 21:51Z, « parfait » à cette voie, [R-18]) ; Prefect donne chaque exécution au worker libre.
11. [R-11] **18/12, mise en service complète, zéro maison.**
   Ocyan 18/12 18:54Z :
   « reprend la mise en service complète de tous les modules confondus dans le bon ordre, sans griller aucune étape,
   en exterminant tout ce qui est homemade puis en le remplaçant par les modules officiels. C'est ça le plan. »
   Ordre : socle, puis modules de la chaîne Reel, puis le reste du registre, un module à la fois (docs/FOCUS.md
   [F-17]). Une pièce maison n'est arrêtée qu'une fois son module officiel prouvé EN SERVICE.
12. [R-12] **18/12, plafonds de CPU de l'eau.** (VPS relevé à 55 % le 19/12 16:37Z, [R-26].)
   Ocyan 18/12 19:23Z : « Puis la charge du VPS, ça peut rester à 30. La charge du CPU, ben là je parle de toutes les
   CPU confondues, mais la charge du CPU du VPS doit rester en bas de 30. La charge du CPU de la tour peut monter à 85.
   Puis la charge du CPU du PC portable peut également monter à 85. »
   Remplace « VPS sous 25 % » et « écart sous 30 points ». Le portable calcule sur secteur seulement (docs/FOCUS.md
   [F-18]).
13. [R-13] **18/12, les modules fondateurs d'abord.**
   Ocyan 18/12 19:25Z : « Assure-toi de d'abord mettre en service les modules fondateurs. Ceux qui font chier tout le
   reste s'ils ne sont pas implémentés. Un petit exemple, c'est Slot puis Backstage puis Prometheus. Plus le suivi
   constant avec la charte de en service. »
   Ordre : Prometheus, Sloth, Backstage + Tech Insights, puis le reste du socle (docs/FOCUS.md [F-19]).
14. [R-14] **18/12, les skills de Matt Pocock sont la bible de tout le système.**
   Ocyan 18/12 19:25Z : « Puis je veux également que le module skill de Matt Pocock devienne une bible pour l'ensemble
   du système, parce que tout ce qu'il y a là-dedans, c'est de l'or. »
   Hermes et chaque session Claude Code travaillent d'abord avec mattpocock/skills (commit figé dans skills-lock.json) :
   Hermes les lit dans ~/empire-ia/skills/mattpocock (skills.external_dirs, rôle hermes_config), les sessions dans
   .claude/skills (CLAUDE.md). Avant toute tâche, l'agent cherche le skill qui la couvre (diagnosing-bugs, tdd,
   improve-codebase-architecture, to-tickets, handoff, triage, grill-me…) et le suit. Une méthode maison ne remplace
   jamais un skill de ce module.
15. [R-15] **18/12, les pannes connues de chaque module lues avant de l'installer.**
   Ocyan 18/12 21:21Z : « how is it called when a module knows every "issues" encountered with a repo to avoid doing
   them us as well [...] install the module from start to EN SERVICE without any bugs occuring, blocages, errors ».
   Méthode (base d'erreurs connues d'ITIL 4, pré-mortem, AMDEC) : avant le premier changement sur une machine, la
   session lit avec github-mcp-server (ou `gh api`) les issues ouvertes et fermées, les notes de version et la doc de
   dépannage du module pour sa version figée ; chaque panne qui nous touche devient un réglage du rôle et un test rouge,
   écrits dans docs/erreurs_connues/<module>.md (modèle MODELE.md), dans la même PR que l'installation
   (docs/PLAN_MISE_EN_SERVICE.md section 5.1). La CI refuse un nouveau rôle sans ce fichier.
16. [R-16] **18/12, exterminer le cycle « annoncer, puis corriger ».**
   Ocyan 18/12 21:31Z : « J'ai trouvé ce qui tue notre système … cela doit être exterminé pour de bon » (issue #181).
   Ce qui le tue : un niveau annoncé puis corrigé plus tard, une cause supposée donnée comme vraie, un trou découvert au
   fil de ses questions. Quatre règles, pour Hermes et chaque session, chacune vérifiée en CI :
   1. Niveau mesuré seulement : aucun niveau ni compte de modules n'est rapporté s'il ne vient pas du vérificateur
      indépendant (alarmes Sloth dans Prometheus, Backstage Tech Insights), cité avec sa lecture et son heure. Tant que
      ces deux ne sont pas EN SERVICE, le chiffre se lit dans Prometheus (empire:module:niveau), avec son heure ;
      etat/vrai_compte.txt est retiré le 19/12.
   2. Cause vérifiée seulement : aucune hypothèse n'est envoyée à Ocyan comme cause. Vérifier d'abord (skill
      diagnosing-bugs : une commande qui passe au rouge sur le défaut), ou ne rien dire.
   3. Trou au plan, pas en surprise : tout trou trouvé entre dans docs/PLAN_MISE_EN_SERVICE.md, section 12, avec son
      heure, sa preuve et son module officiel, avant d'être annoncé.
   4. Pannes connues d'abord : avant chaque module, les pannes connues sont lues et écrites, selon [R-15]
      (docs/erreurs_connues/, section 5.1 du plan).
17. [R-17] **18/12, la carte des fonctionnalités de chaque module.**
   Ocyan 18/12 21:37Z : « Il suffit d'être assez proche des modules qu'on a déjà, puis de savoir exactement toutes les
   fonctionnalités que les modules qu'on a déjà font vraiment. D'où l'importance de savoir toutes les fonctionnalités
   d'un module. » Puis 21:38Z : « Fais ça en parallèle pour qu'on puisse garder un bon rythme. »
   Chaque module décidé a sa carte docs/fonctionnalites/<module>.md (modèle MODELE.md) : version figée, sources
   officielles lues, une ligne par fonctionnalité avec ON, OFF et sa raison, À ACTIVER ou SANS OBJET, et la pièce
   maison qu'elle peut remplacer ; liée à sa fiche Backstage une fois Backstage EN SERVICE. Avant de chercher un
   nouveau module ou de déclarer un trou, on lit d'abord ces cartes. Ce travail se fait en parallèle, dans le dépôt
   seulement (docs/PLAN_MISE_EN_SERVICE.md section 5.3).
18. [R-18] **18/12, Nomad distribue tout le travail, par défaut.**
   Ocyan 18/12 21:42Z : « bah il faut que ça se fasse tout seul par défault. il ne faut pas qu'on est a niaiser avec
   ça. il faut que ce soit EN SERVICE de base base base. comme ça c'est nomad qui distribue tout le travail
   équitablement. » 21:43Z : « on s'assure donc de terminé tout travail en cours ou si possible de l'arrêter a un
   checkpoint ou il peut reprendre sur nomad par défault. » 21:44Z : « c'est la priorité. comment mettre mettre nomad
   par défault? et assigner comme orchestrateur de la charge de travail? »
   1. Tout nouveau service ou travail de module se déploie comme job Nomad, sans machine imposée : Nomad le place
      (algorithme spread, imposé à chaque passage par le rôle nomad) dans la place libre sous les plafonds, réservés
      dans chaque client Nomad (VPS 30 %, tour 85 %, portable 85 % et sur le secteur seulement).
   2. Un service lancé hors Nomad (unité systemd ou Docker direct posée par un rôle) est refusé par la CI, sauf
      exception écrite avec sa raison dans ci/regles/hors_nomad_exceptions.txt : il lit les fichiers d'une machine,
      c'est une sonde du noyau, c'est le cerveau de Hermes, ou c'est l'entrée Internet. Les services d'avant la règle
      sont dans ci/regles/hors_nomad_a_migrer.txt, liste figée qui ne fait que descendre. Catégories remplacées le 19/12 03:38Z par
      [R-23] : socle ou pièce maison seulement.
   3. Les workers Prefect tournent comme jobs Nomad, un par machine ; Prefect donne chaque exécution au worker libre du
      pool (aucune intégration officielle Prefect vers Nomad n'existe, rien d'inventé).
   4. Aucun travail perdu ni repris de zéro : un travail en cours se termine, ou s'arrête à un point de reprise
      (résultats Prefect persistés et cache, arrêt propre de Nomad) et reprend sur Nomad.
19. [R-19] **18/12, savoir quelles fonctions chaque module réserve à sa version payante.**
   Ocyan 18/12 21:56Z : « c'est tellement de l'enshiffication. trouve le module officiel le plus qualifié du marché qui
   vient combler ce trou du au gatekeeping de nomad. techniquement il faudrait toujours savoir quelle module a une
   version payante qui gatekeep les fonctionnalités comme sa on peut élargir davantage la recherche de module officiel
   qualifié pour contrer le gate keeping des compagnies et l'enshittification. » Et : « il y a toujours des solutions
   partout. il suffit d'être persévérent et positif. »
   Chaque module a sa ligne dans la section « Fonctions payantes (open core) » de docs/REGISTRE_MODULES.md : son édition
   payante, les fonctions qu'elle réserve, et pour chacune le module officiel libre qui la remplace, ou SANS OBJET avec
   la raison, avec la source lue et sa date. Avant de déclarer une fonction impossible parce qu'elle est payante, on
   cherche son remplaçant officiel libre et on l'écrit là. Le socle et les fondateurs d'abord, puis chaque module
   avec sa carte des fonctionnalités ([R-17]).
20. [R-20] **18/12, une erreur corrigée = toute sa classe bloquée (CAPA).**
   Ocyan 18/12 22:24Z : « Tout ça, là, s'il y a une correction, là, faut pas que ça soit à chaque fois du cas par cas.
   C'est pas juste, OK, pour ce problème-là, pour cette erreur-là, on va la corriger. Là, on va recommencer pour
   d'autres. On va refaire la même erreur pour d'autres affaires. Pareil. Puis on va tourner en boucle parce qu'on est
   con. Non. Je veux pas de ça. Soit tu trouves le module officiel qui empêche de faire ces erreurs-là. Ou tu trouves le
   gap. Ou tu trouves la manière que ça arrive plus jamais. »
   1. Chaque erreur a sa ligne dans docs/CAPA.md : ce qui est arrivé, sa classe (ce qui permettrait la même erreur
      ailleurs), et la garde qui bloque toute la classe, un test de ci/regles/regles.py. La CI refuse une garde qui
      n'existe pas. Une erreur sans garde de classe n'est pas corrigée.
   2. La classe « code jamais joué pour de vrai » est gardée par Molecule (ansible/molecule, cadre de test officiel
      d'Ansible) : séquence complète syntax, check, converge, idempotence, verify, avec un verify qui lit le résultat
      réel. Tout nouveau rôle y entre ; les rôles d'avant sont dans ci/regles/molecule_a_couvrir.txt, liste figée qui
      ne peut que descendre.
21. [R-21] **19/12, fini le « 1 par 1 » : tout ce qui est prêt se fait en parallèle, Nomad répartit tout.**
   Ocyan 19/12 02:23Z : « c'est fini le 1 par 1, puis un module à la fois. Tout ce qui peut être fait qui ne demande
   pas une étape antérieure, on le fait. » ; « que ce soit nomade qui gère tout, puis qui puisse répartir lui-même la
   charge de travail équitablement. » ; « le chiffre va aller à 0 sur 10 » (passes GitOps en échec, si la base
   d'erreurs connues est prise au sérieux). 02:24Z : « 30% pour le VPS max, puis 85% pour la tour et le portable. »
   02:34Z : « tout ce qu'on lance en ce moment doit être lancé à partir de Nomad parce que c'est lui qui dirige puis
   qui s'assure de l'équité énergétique et de la distribution. » Hermes aussi : tout ce qu'il lance passe par Nomad
   (job soumis au serveur Nomad de la tour), jamais un processus lancé à la main sur une machine.
   03:26Z : « c'est pas GitHub [GitOps] qui devrait dire à Nomad de replacer son travail. Genre, Nomad, il devrait
   être autonome. Puis respecter les limites. [...] le VPS, c'est $30 max. Puis que la tour, puis le portable, c'est
   85% max. » Nomad tient lui-même les plafonds : chaque client réserve la part au-delà de son plafond, chaque
   conteneur est tenu à sa part (cpu_hard_limit).
   Détail et tests : docs/FOCUS.md [F-25]. Remplace [R-08] (un module à la fois).
22. [R-22] **19/12, plus de contradiction : une seule source par mesure.**
   Ocyan 19/12 03:06Z : « plus de contradiction svp ». Le même chiffre est lu partout au même endroit : le CPU de
   chaque machine dans Prometheus (machine:cpu_travail:pourcent), pour la charte, Sloth et etat/eau.txt. Deux chiffres
   différents pour la même mesure sont une faute, pas un débat. Détail et test : docs/FOCUS.md [F-26].
23. [R-23] **19/12, TOUT est un job Nomad, sauf le socle.**
   Ocyan 19/12 03:38Z : « enfaite pourquoi TOUT TOUT TOUT n'est pas un job nomad? nomad/autoscaler devrait toujours
   avoir une grip sur tout au complet. » Hors Nomad : seulement le socle (ce qui fait tourner Nomad ou l'installe) et
   les pièces maison qui attendent leur remplaçant. Détail : docs/FOCUS.md [F-27], docs/NOMAD_PARTOUT.md. Hermes aussi :
   son cerveau devient un job Nomad contraint au VPS.
24. [R-24] **19/12, les niveaux vivent dans Prometheus, jamais écrits.**
   Ocyan 19/12 03:51Z : « les valeurs EN SERVICE ne doivent pas être écrite par personne. ça ne doit jamais être
   fixe. la mention doit changer en un clin d'oeil. ça ne doit jamais être statique. pcq c'est en LIVE rien d'écrit
   par personne. si c'est EN SERVICE c'est pcq c vrm en service. » 03:52Z : « il faut la définir proprement par
   contre. » 04:02Z : « dès que c'est autre chose que EN SERVICE on le vois dans l'instant? »
   Le niveau de chaque module est une règle d'enregistrement de Prometheus (empire:module:niveau, toutes les 30 s),
   calculée depuis la preuve nommée dans sa fiche ; la descente part sur ntfy au même cycle (alerte ModuleDescend).
   Charte v2 et ses 10 règles : docs/CHARTE_STATUTS.md. Tout niveau cité se lit dans Prometheus, avec l'heure.
25. [R-25] **19/12, rien n'entre au registre sans être le meilleur de sa catégorie.**
   Ocyan 19/12 07:04Z : « moi, par contre, je veux toujours avoir le meilleur module. Le module officiel le plus
   qualitatif du marché. Donc, avant d'ajouter quoi que ce soit au registre, il faut s'assurer que ce soit le meilleur
   de sa catégorie. » Toute nouvelle fiche de docs/SLO_MODULES.json (numéro au-dessus de 583) porte « comparaison_marche » :
   la catégorie, au moins deux concurrents officiels lus (dépôt, étoiles, dernière version) et la raison du choix.
   Sans cette comparaison, la CI refuse la fiche (test meilleur_du_marche).
26. [R-26] **19/12, le plafond du VPS monte à 55 %.**
   Ocyan 19/12 16:37Z : « okay donc on monte la limite permise a 55% pour le vps ». Remplace les 30 % de [R-12] ;
   55 % reste sous les 60 % où Hostinger commence à vider les crédits CPU du VPS. Tour et portable restent à 85 %.
   Détail et test : docs/FOCUS.md [F-29].
