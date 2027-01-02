# CHARTE DES STATUTS DE MODULE (v2, 19/12/2026, décidée par Ocyan ; v1 du 17/12)

Ocyan 19/12 03:51Z : « les valeurs EN SERVICE ne doivent pas être écrite par personne. ça ne doit jamais être fixe. la
mention doit changer en un clin d'oeil. ça ne doit jamais être statique. pcq c'est en LIVE rien d'écrit par personne.
si c'est EN SERVICE c'est pcq c vrm en service. » 03:52Z : « il faut la définir proprement par contre. »

## Règle 0
Personne n'écrit un statut à la main : ni Ocyan, ni Hermes, ni Claude, ni aucun agent.
Le statut est CALCULÉ par le vérificateur. Tout autre statut est faux.
En v2, le vérificateur est Prometheus : il recalcule le niveau de chaque module toutes les 30 secondes. Aucun niveau
n'est écrit dans un fichier, ni dans le dépôt, ni sur une machine.

## La fiche obligatoire de chaque module (Backstage catalog-info + objectif au format natif de Sloth)
- raison_d_etre : pourquoi il existe, en une phrase
- mission : « ce module doit faire X »
- question_live : « fait-il X en ce moment même ? »
- type : cadencé | événementiel | garde | secours
- objectif : une phrase
- sli_requete : la requête qui mesure le résultat (PromQL, API Prefect, SQL, mtime + hash)
- slo_seuil : le seuil chiffré (ex. au moins 1 Reel valide par jour ; VPS < 55 % CPU)
- fenetre : la durée sur laquelle on mesure
- verificateur : qui mesure (jamais le module lui-même ni Hermes)
- canari : la fausse entrée ou panne injectée et sa fréquence (obligatoire sauf type cadencé)
- sens_attendu : hausse | baisse | cible
- proprietaire, depend_de

Sans fiche complète, un module ne peut pas dépasser RÉPOND.

## La preuve de chaque niveau, nommée dans la fiche (champ « preuve » de docs/SLO_MODULES.json)
Chaque fiche nomme exactement ce que Prometheus lit pour chaque niveau : installe, demarre, repond, travail, canari,
le nombre de copies attendues (copies) et la fenêtre de remontée (remontee). Une preuve est une mesure de Prometheus
(PromQL), un job Nomad, ou un objectif de Sloth. Sans preuve nommée, le module reste DÉCIDÉ : on ne cherche jamais sa
preuve par ressemblance de nom.

## Les niveaux
Chaque niveau demande sa propre preuve ET celles des niveaux d'en dessous. Le niveau d'un module est le plus haut dont
toutes les preuves tiennent en ce moment.

1. DÉCIDÉ : Ocyan a dit oui. Preuve : sa phrase datée (colonne « décidé par »).
   Exemple : Nomad à trois serveurs est décidé, mais un seul serveur existe : il reste DÉCIDÉ.
2. INSTALLÉ : le module existe sur la machine, version figée. Preuve : Nomad connaît son job, ou Prometheus lit sa
   mesure (preuve installe).
   Exemple : le job prefect-worker est connu de Nomad mais aucune copie ne tourne : INSTALLÉ, pas DÉMARRÉ.
3. DÉMARRÉ : le nombre de copies attendu tourne en ce moment, sur chaque machine prévue. Preuve : Nomad compte ses
   copies en cours, ou Prometheus les voit répondre (preuve demarre, autant de copies que la fiche en demande).
   Exemple : le worker tourne, mais sa sonde de vie est rouge : DÉMARRÉ, pas RÉPOND.
4. RÉPOND : sa sonde de santé est verte. Il est vivant. Ça ne veut PAS dire qu'il travaille.
   Preuve : sa sonde de vie (up, ready, health, statut 200) lue en ce moment (preuve repond).
   Exemple : Prometheus répond « prêt », mais une machine n'a aucune mesure de CPU : RÉPOND, pas EN SERVICE.
5. EN SERVICE : les 4 conditions sont vraies au moment où on lit :
   a. sa fiche est complète, raison d'être et mission claires ;
   b. un vérificateur indépendant mesure son RÉSULTAT (Gatus ou Prometheus de l'extérieur).
      Une preuve vérifie le travail, pas seulement la réponse : une preuve qui vérifie seulement que le module
      répond (statut 200, up, ready, health) prouve RÉPOND, jamais EN SERVICE (règle du 19/12 03:19Z : la preuve
      slo-prometheus restait verte alors que le portable n'avait aucune mesure de CPU) ;
      le travail se mesure sur une VRAIE entrée → sortie consommée en aval (un client réel lit le résultat) : une
      preuve satisfaite seulement par le canari du module, ou par une métrique que le système émet de toute façon
      (tautologie, p. ex. un module qui ne fait que compter sa propre sortie), prouve RÉPOND, jamais EN SERVICE ;
      une telle preuve synthétique porte « travail_synthetique: true » dans la fiche et plafonne le module à RÉPOND
      (empire:module:travail_synthetique, lu par le calcul du niveau) ;
   c. le résultat atteint son objectif chiffré sur chaque fenêtre récente déjà « rincée » (1 h, 6 h, 1 j, 3 j) : une
      fenêtre n'est exigée qu'une fois nettoyée de tout échec d'avant la réparation, donc un module réparé n'est
      jamais puni par son passé ;
   d. garde, secours, événementiel : le canari a été traité de bout en bout dans la fenêtre.
   Réponse à la question live : OUI.
   Preuve : aucune alerte page de Sloth n'est en feu et sa mesure existe dans la dernière heure (preuve 4.5t), son
   taux d'erreur reste sous le budget de l'objectif sur chaque fenêtre récente rincée (preuve travail, 5t), le canari
   est passé (preuve canari, 5c), et tout cela tient depuis une fenêtre complète (remontee, 1 h par défaut, stable).
   Le budget d'erreur sur 30 jours n'est PLUS une porte de EN SERVICE : un budget brûlé avant la réparation ne bloque
   plus rien ; il devient le badge non bloquant ÉPROUVÉ (empire:module:eprouve, « 5★ »).
   Exemple : le worker répond et a fini des flux il y a 3 jours, mais aucun flux dans la dernière heure : la mesure
   est illisible, il reste RÉPOND.

PROBATION EN SERVICE (4.5, juste en dessous de EN SERVICE ; décision d'Ocyan 19/12 16:05 ET : « on le classe comme
terminé parce que le résultat va venir plus tard ») :
   les preuves des niveaux 2 à 4 sont vertes maintenant, le canari est passé, et le travail se juge sur des fenêtres
   courtes (décision d'Ocyan 19/12 22:26Z, « oui pour la charte. tant que ça ne brise rien ») : aucune alerte de
   brûlure de budget de Sloth en feu sur 1 h et sur 6 h (alerte page, méthode multi-fenêtres du SRE workbook de
   Google, celle de Sloth), mesure lue dans la dernière heure. Le budget restant sur 30 jours n'est PAS exigé, ni pour
   la probation NI pour EN SERVICE : un module réparé ne reste pas bloqué des semaines par des échecs d'avant sa
   réparation (Prefect 19, 328 et 348 le 19/12). EN SERVICE (5) exige en plus que le travail respecte son objectif sur
   les fenêtres récentes déjà rincées (preuve 5), tenu sur une fenêtre complète (remontee, 1 h par défaut, règle 6) :
   un module sain réparé monte EN SERVICE en ~1 h (décision d'Ocyan 30/12 : « la probation devrait durer 1 h »).
   Le module compte comme terminé : la session passe au module suivant, aucune issue pousse-en-service (règle 11).
   Il devient EN SERVICE tout seul après une fenêtre verte complète, et retombe au niveau prouvé d'avant au même cycle
   si une preuve devient rouge (alerte ModuleDescend).
   Preuve : empire:preuve:ok{niveau="4.5"} vaut 1 en ce moment (4.5t, travail sain maintenant, et 5c, canari) ;
   empire:preuve:stable (preuve 5, travail dans l'objectif sur les fenêtres rincées, sur toute la fenêtre de remontée)
   ne tient pas encore.
   Exemple : LiteLLM vient d'être poussé, son canari est passé il y a 10 minutes et son travail tient son objectif sur
   les fenêtres récentes : PROBATION EN SERVICE ; dans 50 minutes de vert il sera EN SERVICE, sans que personne n'écrive
   rien.

Hors échelle :
- DÉGRADÉ = il travaille, mais rate son objectif chiffré (budget d'erreur épuisé ou alerte page en feu). Compté à part,
  jamais comme EN SERVICE.
- ILLISIBLE = la mesure d'un niveau manque ou est périmée (collecte ratée). Le module garde le niveau prouvé au cycle
  d'avant ; il ne monte jamais par défaut, et il tombe dès qu'une preuve lue est fausse (issue #614 : Langfuse 34,
  worker Prefect 20 et quota 26 tombaient à DÉCIDÉ sur une collecte ratée).
- RETIRÉ = arrêté, masqué ou remplacé par décision d'Ocyan (champ retire de la fiche, avec sa phrase datée). Il sort du
  compte au passage qui applique la décision.

## Les 10 règles du calcul (v2)
1. Le niveau est une règle d'enregistrement de Prometheus (empire:module:niveau), évaluée toutes les 30 secondes.
   Rien n'est « généré à chaque passage ».
2. La preuve de EN SERVICE mesure la sortie du travail (objectif de Sloth). up, statut 200 ou processus vivant ne
   donnent jamais plus que RÉPOND.
3. Mesure absente ou périmée = ILLISIBLE, jamais OK par défaut, jamais fausse non plus : le niveau prouvé est gardé.
4. La preuve couvre chaque machine et chaque copie (copies de la fiche).
5. Un module arrêté ou masqué tombe au même cycle (sa preuve demarre ne tient plus) ; un module retiré ou remplacé
   sort du compte (RETIRÉ).
6. La descente est immédiate, avec l'alerte ModuleDescend sur ntfy au même cycle. La remontée à EN SERVICE attend
   une fenêtre complète verte ; pendant cette fenêtre, le module est PROBATION EN SERVICE (4.5).
7. La seule vue est Backstage (plugin Prometheus). Tout texte qui cite un niveau le lit dans Prometheus, avec l'heure
   de la mesure. Aucun niveau n'est écrit dans le dépôt.
8. Chaque niveau est défini par sa preuve exacte, avec un exemple qui le distingue de son voisin (section ci-dessus).
9. La preuve d'un module est nommée dans sa fiche, jamais trouvée par ressemblance de nom.
10. Les niveaux 2 et 3 se lisent en continu (Nomad, node_exporter), pas par osquery à chaque passage.

## Le but : EN SERVICE, seul point d'arrêt (règle 11)
Ocyan 19/12 06:14Z : « tous les modules qui ne sont pas en service, faut même pas se poser la question de est-ce qu'on
le laisse à répondre ou on le laisse à décider. Non. Il faut que ça se fasse automatiquement. Le fait que ça se rende en
service tout seul, parce que c'est le but final » ; « en service, c'est le seul moment où est-ce qu'on arrête de pousser
un module vers l'étape supérieure ».

11. EN SERVICE est le seul niveau où l'on arrête de pousser un module ; PROBATION EN SERVICE compte comme terminé
    (Ocyan 19/12 16:05 ET), parce qu'il monte seul à EN SERVICE sans autre travail. DÉCIDÉ, INSTALLÉ, DÉMARRÉ, RÉPOND, ILLISIBLE et
    DÉGRADÉ sont des étapes, jamais un endroit où un module reste : personne ne décide de l'y laisser, personne ne pose
    la question. La poussée est mécanique : tant que Prometheus calcule un module sous PROBATION EN SERVICE (4.5)
    pendant 10 minutes,
    l'alerte ModuleSousEnService est en feu, et Alertmanager la donne à alertmanager-to-github
    (pfnet-research/alertmanager-to-github, module 582), qui ouvre une issue par module dans le dépôt (étiquettes
    pousse-en-service et session:<session de sa couche>, champ « session » de la fiche, « modules » par défaut). L'issue
    se ferme seule quand le module atteint PROBATION EN SERVICE ou EN SERVICE et se rouvre seule s'il redescend. Seul un module RETIRÉ (décision
    d'Ocyan) sort de la poussée, parce qu'il sort du calcul. La session de la couche prend l'issue et amène le module à
    l'étape suivante, jusqu'à EN SERVICE ; un module sans preuve nommée commence par sa preuve, écrite dans sa fiche.

## Comment tout le monde en parle
Format obligatoire : « <module> : <NIVEAU> (<chiffre mesuré>, <heure de la mesure>) ».
Interdit : dire « en service », « ça marche », « c'est fait », « noté » sans la preuve de niveau 5 verte lue à l'instant.
Si on ne sait pas : dire le niveau prouvé le plus haut, rien de plus.

## Les modules officiels qui appliquent la charte
Prometheus (règles d'enregistrement roles/verite/templates/regles_niveaux.yml.j2 : empire:module:niveau,
empire:module:illisible, empire:modules:par_niveau, alertes ModuleDescend et ModuleSousEnService),
alertmanager-to-github (une issue par module sous EN SERVICE, fermée seule à EN SERVICE),
Sloth (format natif des objectifs, règles et
alertes SLO page et ticket), Nomad (copies en cours de chaque job), blackbox_exporter (canaris),
Backstage (catalogue + Tech Insights scorecards qui bloquent EN SERVICE sans fiche complète, plugin Prometheus qui affiche
le niveau live), Gatus (sondes RÉPOND), Alertmanager → ntfy (alerte instantanée à Ocyan sur toute baisse de niveau),
Conftest en CI (refuse un commit qui écrit un statut à la main ou une fiche incomplète), promtool en CI (teste le calcul
des niveaux : outils/tests_prometheus/niveaux.yml).

## Où elle vit (tout le monde la voit)
- docs/CHARTE_STATUTS.md dans le dépôt GitOps (source unique)
- SOUL.md de Hermes, chargé à chaque démarrage
- les fichiers de règles de chaque agent (AGENTS.md / CLAUDE.md)
- page d'accueil de Backstage
- mémoire de Claude Duet
Les niveaux eux-mêmes ne vivent que dans Prometheus. etat/vrai_compte.txt (compte_modules.py) est retiré le 19/12 (Ocyan
17:47Z) ; la colonne Statut de docs/REGISTRE_MODULES.md, pièce maison de la v1, est retirée une fois Backstage prouvé.
