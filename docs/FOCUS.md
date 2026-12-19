# FOCUS d'Empire IA (Ocyan, 17/12 15:22)

[F-00] Ces six points passent avant tout le reste, dans cet ordre. Un lot qui ne sert aucun d'eux attend.

1. [F-01] **Hermes reste sur le VPS.** Son cerveau est un seul processus permanent sur le VPS. Seules ses tâches de dépôt
   partent dans le cloud d'Anthropic (claude --cloud).
2. [F-02] **Squelette au maximum.** Le moins d'appels de modèle possible : tout appel qui revient devient du code (tâche Hermes
   --no-agent, filtre de réveil, cache Prefect INPUTS). Mesure : etat/squelette.txt.
3. [F-03] **L'eau et le cloud d'Anthropic.** Chaque machine porte la même part de sa capacité ; le travail des agents part dans
   le cloud d'Anthropic. Mesure : etat/eau.txt, plafonds de [F-18] (VPS 55 % max, tour et portable Windows 85 % max, portables Ubuntu 90 % max). Ocyan 18/12 18:15Z :
   l'eau = Nomad (répartition de charge) ; Prefect = orchestration (étapes, horaires, reprises, cache).
4. [F-04] **La charte des statuts comprise et appliquée par tous** (docs/CHARTE_STATUTS.md). Personne ne dit « en service »
   sans la preuve de niveau 5, au format « module : NIVEAU (chiffre, heure) ».
5. [F-05] **Zéro maison, mais jamais retiré sans suite.** Chaque pièce maison retirée est remplacée par son module officiel EN
   SERVICE. Les TROUs laissés par zéro maison et les modules arrêtés par erreur passent en premier.
6. [F-06] **Chapitre terminé = TOUS les modules EN SERVICE selon la charte.** Mesure : Prometheus, empire:modules:par_niveau (toutes les 30 s).

Règles de travail qui vont avec :
- [F-07] Ne lancer en parallèle que les lots qui ne demandent aucune étape à Ocyan (sudo, clic OAuth, création de compte).
  Un lot qui en demande une attend, et Ocyan est prévenu avant.
- [F-08] Ne pas perdre le focus : chaque lot dit en une ligne lequel des six points il sert.
- [F-09] Quand Ocyan dit « rappelle-toi », la ligne va dans docs/RAPPELS.md par commit (chargé par Hermes), jamais dans la
  seule mémoire d'une conversation, qui se compresse.
- [F-10] Aucune panne ni perte annoncée à Ocyan sans preuve mesurée du travail manquant (sonde rouge, ou fichier daté qui
  montre le travail attendu et absent). L'arrêt d'une pièce n'est pas une preuve : il faut d'abord vérifier si un
  autre module fait ce travail et si ce travail est attendu en ce moment. Ocyan 17/12 16:09 : « je ne publie même plus
  de vidéos depuis presque 2 semaines… eversell n'est pas brisé » (un TROU avait été annoncé comme des ventes perdues).
- [F-11] (Corrigé le 19/12 17:56Z par Ocyan.) La chaîne Reel n'a jamais été interdite. Ocyan 19/12 17:56Z : « Pour la
  chaîne Reel, je t'ai jamais interdit d'y toucher. J'ai dit que je voulais qu'on se calme. Tout ce qui était maison pour
  le remplacer le plus vite possible. » Ses mots du 17/12 16:21 (« t'occupes pas de ça la toi [...] le procéder d'en ce
  moment pour les reels est obsolète. concentre toi sur le focus ») voulaient dire : pas de réparation à la main de la
  méthode actuelle, on se calme. Chaque pièce maison de la chaîne Reel est remplacée par son module officiel le plus
  qualifié (remplaçant prouvé d'abord, puis la pièce retirée, [F-17]), comme partout ailleurs ; Ocyan valide les Reels
  dans son canal ; ses verdicts restent des données (verdicts_ocyan.jsonl).
- [F-12] (Périmètre remplacé le 18/12 18:54Z par [F-17].) Ocyan 18/12 07:49Z : « jouer seul le module touché ».
  Seul point encore en vigueur : chaque commit joue seulement le rôle qu'il touche (roles_a_jouer.py, contrôleur sur la
  tour, preuve : 3 commits de suite appliqués en moins de 5 min, durée lue dans etat/delais_tour.txt).
- [F-13] Ocyan 18/12 07:53Z, « Plus de relecture de tous les modules. C'est terminé » : le premier point du périmètre
  [F-12] est absolu, aucun passage (VPS, tour, filet de 6 h) ne rejoue tous les rôles, voir docs/RAPPELS.md [R-06].
- [F-14] Ocyan 18/12 10:03Z, module ajouté au périmètre [F-12] : « MET EN SERVICE LE MODULE QUE JE VIENS DE COLLER ICI. IL
  EST SENSÉ RÉGLÉ TOUS NOS PROBLÈMES » (mattpocock/skills, « the whole thing should've been our bible since the very
  beginning »). Les skills sont dans .claude/skills (sessions Claude Code) et ~/empire-ia/skills/mattpocock (Hermes,
  skills.external_dirs), commit figé dans skills-lock.json ; improve-codebase-architecture passe tous les 3 jours sur ce
  dépôt et chaque candidat retenu devient une issue « architecture » (issue #109, fiche 366).
- [F-15] Ocyan 18/12 10:03Z : « hermes doit être au courant de tout ce qu'on fait. pas lui personnellement mais il doit y
  avoir des traces de tout ce que je te dis ici et de tout ce qu'on fait/ ce qu'on essaye de faire / les défis / les
  blocages ». Ce journal est personnel : il ne va jamais dans ce dépôt, public depuis le 18/12 ; il va dans un stockage
  privé que Hermes lit : le dépôt GitHub privé ocyanbrown-dot/empire-ia-journal (Ocyan 18/12 14:03Z « j'ai dit oui
  pour créer le GitHub privé »), un fichier par jour journal/AAAA/AAAA-MM-JJ.md, lu par Hermes avec son serveur MCP
  GitHub (rôle hermes_config). Avant de reprendre un travail, Hermes lit le fichier du jour et celui de la veille.
- [F-16] Ocyan 18/12 14:18Z, le module de Matt Pocock (mattpocock/skills) EN SERVICE avec des preuves, pas de la méthode
  en paroles : « je veux des vraies preuves… comment tu vas l'imposer dans le système pour de bon… ce repo-là, c'est
  également un module complet » ; 14:19Z « Gatus peut se tromper. Il faut des preuves d'accomplissement ». Toute PR
  qui change du code (.py ou .sh des rôles, d'outils/, de ci/) apporte un test pytest sous tests/ qui ÉCHOUE sur main
  et PASSE sur la tête (skills tdd et diagnosing-bugs). ci/preuve_rouge_vert.py le vérifie dans la barrière 1 et
  refuse la PR sinon ; seule exception, « Comportement inchangé » écrit dans la PR, tests verts partout, sans compter
  comme preuve. Le niveau de skills-pocock suit la charte (fiche, SLI mesuré de l'extérieur, canari), jamais Gatus seul.
- [F-17] Ocyan 18/12 18:54Z, remplace le périmètre de [F-12] :
  « reprend la mise en service complète de tous les modules confondus dans le bon ordre, sans griller aucune étape,
  en exterminant tout ce qui est homemade puis en le remplaçant par les modules officiels. C'est ça le plan. Puis là,
  si l'eau fonctionne pour de vrai en ce moment, le travail va être réparti sur la tour, sur le portable et sur le
  VPS. Go! » Ordre (Ocyan 17/12 21:46) : 1) le socle (LiteLLM porte + cache, Langfuse, garde de quota + GLM, Prefect +
  Nomad (l'eau), maillage, ntfy, Alertmanager, Gatus, Sloth, Prometheus, ansible-pull, Backstage + Tech Insights) ;
  2) les modules de la chaîne Reel (audit-production/inventaire_modules_production.md) ; 3) le reste du registre. Le
  socle fondateur passe avant tout ([F-30]) ; dans cet ordre, tout ce qui n'attend pas une étape antérieure avance en
  parallèle ([F-25]) et un module qui rate sa preuve repasse en tête ([F-21]). Chaque pièce maison sort dans le
  lot du module officiel qui la remplace : le remplaçant prouvé EN SERVICE d'abord, puis la pièce arrêtée et
  supprimée (historique git seulement). Chaque installation et chaque job lourd est placé par Nomad selon la place
  libre sous les plafonds de [F-18] : ce travail est la charge réelle qui prouve l'eau (etat/eau.txt,
  lecture en direct sur 15 min). [F-13] reste : jamais tous les rôles rejoués d'un coup ; la chaîne Reel suit la même règle ([F-11], corrigé
  le 19/12 17:56Z).
- [F-18] Plafonds de CPU de l'eau, toutes les CPU de chaque machine confondues : **VPS 55 % max, tour 85 % max,
  portable Windows (EliteBook, et son Ubuntu de WSL2) 85 % max, portables Ubuntu (empire-ia-portable1 à 3) 90 % max** (un
  portable ne calcule que sur secteur). Ocyan 19/12 20:40Z, pour les portables Ubuntu : « leur plafond CPU est de 90 %,
  aucune limite du VPS ne s'y applique ». Ocyan 18/12 19:23Z : « La charge du CPU de la tour peut
  monter à 85. Puis la charge du CPU du PC portable peut également monter à 85. » Ocyan 19/12 16:37Z, pour le VPS :
  « okay donc on monte la limite permise a 55% pour le vps ». Hostinger vide les crédits CPU du VPS au-dessus de 60 % de
  ses 2 cœurs : 55 % reste sous ce seuil. Ces plafonds valent pour chaque machine selon sa propre raison : la limite du
  VPS ne s'applique jamais à la tour ([F-31]). Une seule source : eau_plafonds_pct (roles/eau/defaults/main.yml,
  [F-26]), lue par la réserve des clients Nomad, les règles et alertes de Prometheus, l'objectif de Sloth, la sonde
  Gatus et etat/eau.txt. Tests plafonds_eau et plafond_vps_55 ; tout ancien plafond du VPS écrit dans un document est
  refusé par conftest:policy/docs ([F-32]).
- [F-19] Ocyan 18/12 19:25Z, les modules fondateurs d'abord : « Assure-toi de d'abord mettre en service les modules
  fondateurs. Ceux qui font chier tout le reste s'ils ne sont pas implémentés. Un petit exemple, c'est Slot puis
  Backstage puis Prometheus. Plus le suivi constant avec la charte de en service. » Ordre en tête du socle de [F-17],
  chacun avec toutes ses fonctionnalités et extensions actives :
  1. Prometheus (avec node_exporter, blackbox_exporter et Alertmanager) : toutes les mesures, les alertes et la
     preuve de la charte en dépendent ;
  2. Sloth : les SLO et les alertes de brûlure de budget, la condition « SLO tenu » de la charte ;
  3. Backstage + Tech Insights (avec le plugin Prometheus) : le suivi constant des niveaux de la charte, à la place
     du compteur maison compte_modules.py (retiré le 19/12 sur le oui d'Ocyan 17:47Z : Prometheus calcule les niveaux).
  Ensuite le reste du socle de [F-17] dans son ordre.
- [F-20] Ocyan 18/12 20:40Z, le plan : « Je veux un plan concret MAINTENANT qui calcul et considère tous les facteurs vers
  l'objectif qui est la mise en service de tous les modules. » Puis 20:46Z, zéro maison : « J'en veux plus un seul, même
  pas un. Je veux 0. » Le plan est docs/PLAN_MISE_EN_SERVICE.md : chaque lot suit son ordre d'étapes, ses règles
  d'exécution et ses 4 compteurs maison, objectif 0. Il ne remplace aucune règle de ce fichier ; une décision d'Ocyan
  de sa section 9 ou une étape finie le met à jour par PR.
- [F-21] Ocyan 18/12 21:24Z, décision 1 du plan, en réponse à « Le module suivant peut-il commencer pendant que le
  précédent se prouve ? » : « OUI JE DIS OUI. » Le travail en parallèle est réglé par [F-25] ; reste de cette décision :
  un module qui rate sa preuve, il repasse en tête : le travail qui en dépend s'arrête à un point propre et on répare le
  module tombé d'abord.
- [F-22] Ocyan 18/12 21:34Z, décision 2 de docs/PLAN_MISE_EN_SERVICE.md, ce qui compte comme maison : « durant la
  construction du système (en ce moment) rien qu'on a créer nous même n'est valide. tout simplement parce que: they
  know better. notre système aura le droit de faire du homemade lorsqu'il sera mature et compétent. en ce moment ce
  n'est pas le cas. » Puis 21:36Z : « Mais Prefect... Et Prometheus... C'est officiel, ça, non? [...] si on les a pas,
  on va les trouver. Parce que tout existe. » Est maison tout code écrit par nous qui fait un travail (calcul, décision,
  traitement) : script, plugin, crochet, extension, logique d'un flux. Restent seulement : les fichiers de réglage d'un
  module officiel dans son format (YAML, HCL, règles Prometheus et Sloth, sondes Gatus, Colang, app-config, rôles
  Ansible), un flux Prefect qui ne fait qu'enchaîner des modules officiels, et les tests de preuve de [F-16]. Un
  travail sans module trouvé attend : on cherche d'abord dans la carte des fonctionnalités ([R-17]), puis dehors ; on
  ne l'écrit pas. Le droit au maison revient le jour où Ocyan dit le système mature et compétent.
- [F-23] Ocyan 18/12 22:02Z, décision 3 de docs/PLAN_MISE_EN_SERVICE.md, la porte LLM unique : « LA LA je suis tanner de
  se tournage en rond la. il faut tranché et arrêter d'y revenir tout le temps. » Chaque appel de modèle passe par
  agentgateway devant (liste d'appelants, budgets par appelant, gardes de requête et de réponse), puis LiteLLM derrière
  (cache exact et sémantique, alias de bascule Claude et GLM, envoi à Langfuse, garde de sortie). Bifrost, Agent
  Router, Kong AI Gateway, new-api et Higress sont écartés ; TensorZero attend sa carte des fonctionnalités ([R-17]).
  Une décision tranchée par Ocyan ne se repose pas : on l'applique.
- [F-24] Ocyan 19/12 00:32Z : « c'est le goulot. c'est justement a cause de ça que le vps atteint de niveau pas possible.
  quand la répartition sera faite, on pourra arrêter d'avoir peur de déclencher le bridage du cpu. » Puis 00:37Z, « oui
  go. » à l'objectif figé 24 heures. **Objectif du jour, figé 24 heures : l'eau EN SERVICE, la charge du VPS répartie.**
  La charge existe déjà : ce sont les services qui tournent sur le VPS hors de Nomad. L'eau n'est EN SERVICE que quand
  cette charge est répartie, pas quand des workers existent. Ordre : 1) worker Nomad de la tour (cause vérifiée) ;
  2) files Prefect des anciens workers basculées sur Nomad, anciens workers arrêtés ; 3) services de
  ci/regles/hors_nomad_a_migrer.txt qui chargent le VPS passés en jobs Nomad, en parallèle et sans échec, avec la preuve
  (etat/eau.txt) que le VPS reste sous 55 % ([F-18]) pendant que la charge part ailleurs. Toute PR qui ne sert ni l'objectif du
  jour ni une panne qui le bloque attend. Les remarques d'Ocyan pendant ces 24 heures vont dans la liste d'attente
  (issues GitHub, étiquette « attente-objectif »), pas en nouvelle règle, sauf s'il dit explicitement que c'est une
  règle.
- [F-25] Ocyan 19/12 02:23Z : « un seul module à la fois, ça tenait pour mon VPS qui allait exploser hier. Mais là,
  on a 3 appareils. » ; « c'est fini le 1 par 1, puis un module à la fois. Tout ce qui peut être fait qui ne demande
  pas une étape antérieure, on le fait. » ; « faut qu'on arrête de parler du système comme la tour, ou le portable, ou
  le VPS, puis qu'on parle du système en général, puis que ce soit nomade qui gère tout, puis qui puisse répartir
  lui-même la charge de travail équitablement. » ; « il n'y aura pas d'échec de passe GitOps si on fait comme ce que
  j'avais dit pour les modules de base de données d'erreur [...] le chiffre va aller à 0 sur 10 ». Remplace l'ancienne
  règle d'un module à la fois du 18/12 14:25Z :
  1. Tout travail qui n'attend pas une étape antérieure se fait en parallèle, tant que les plafonds de [F-18] tiennent
     (VPS 55 % max, tour et portable Windows 85 % max, portables Ubuntu 90 % max).
  2. Le système est un tout : Nomad place et répartit tout le travail lui-même. Aucun job n'est attaché à une machine,
     sauf contrainte matérielle ou plafond écrit avec sa raison (ligne « # contrainte : » au-dessus de chaque bloc
     constraint de nomad/jobs/*.hcl, test parallele_systeme).
  3. Le frein mesuré est GitHub : Molecule (5 min 39 s sur be323ee) et la file d'attente de main (jusqu'à 14 min).
     Molecule tourne en lots parallèles, un runner par lot ; la durée commit → appliqué est lue dans etat/delais_tour.txt.
  4. Zéro passe GitOps en échec sur 10 : la base d'erreurs connues de chaque rôle touché (docs/erreurs_connues, [R-15])
     est écrite et lue avant le changement ; la CI la refuse absente (ci/pannes_connues.py).
     Ocyan 02:27Z : « Ce qu'on a, c'est pas des erreurs nouvelles. [...] Tout ce qu'on fait en ce moment, ça a déjà été
     fait par le passé par quelqu'un d'autre. » Avant tout correctif, l'issue ou le correctif est cherché dans le dépôt
     officiel du module, puis inscrit dans docs/erreurs_connues avec son test ; un échec n'est jamais présenté comme
     une erreur nouvelle. TruffleHog reste hors des tests de GitHub : scan à part, en flux Prefect placé par Nomad.
  5. Ocyan 02:34Z : « tout ce qu'on lance en ce moment doit être lancé à partir de Nomad parce que c'est lui qui dirige
     puis qui s'assure de l'équité énergétique et de la distribution. » Tout ce qui est lancé, maintenant et ensuite,
     par une session Claude, par Hermes ou par un rôle, est un job Nomad. Un service systemd ou compose hors Nomad n'est
     admis que dans ci/regles/hors_nomad_exceptions.txt avec sa catégorie et sa raison (test hors_nomad_exception, [R-18]).
  6. Ocyan 03:26Z : « Mais c'est pas GitHub qui devrait dire à Nomad de replacer son travail. Genre, Nomad, il devrait
     être autonome. Puis respecter les limites. » (« GitHub » = GitOps, précisé à 03:27Z.) Nomad tient lui-même
     les plafonds de [F-18], sans placement fait à la main par GitOps : chaque client Nomad réserve (bloc reserved)
     (100 - plafond) % de la puissance qu'il mesure lui-même (cpu.totalcompute), donc n'alloue jamais plus que le
     plafond de sa machine, tous ses cœurs confondus ; les plafonds sont lus dans leur seule source
     (roles/eau/defaults/main.yml, [F-26]) ; chaque tâche Docker est tenue à sa part (cpu_hard_limit) ; la part de
     chaque job se règle sur sa mesure (tache_nomad:cpu_mhz:pic_1j dans Prometheus, alerte TacheNomadAuBoutDeSaPart).
     Test nomad_reserve.
- [F-26] Ocyan 19/12 03:06Z : « plus de contradiction svp ». Une seule source par mesure : le CPU de chaque machine est la
  série machine:cpu_travail:pourcent de Prometheus de la tour (vérificateur indépendant). La charte
  (etat/garde_derive.txt), Sloth (slo/eau.yaml) et etat/eau.txt (eau_mesure.py) lisent tous ce même chiffre ; plus aucun
  script ne mesure à côté en lisant un exportateur. Une machine du système sans mesure dans Prometheus déclenche l'alerte
  MachineSansMesure (10 min), et eau.txt la dit « ILLISIBLE » comme la charte la dit « aucune mesure ». Test
  source_unique.
- [F-27] Ocyan 19/12 03:38Z : « enfaite pourquoi TOUT TOUT TOUT n'est pas un job nomad? nomad/autoscaler devrait
  toujours avoir une grip sur tout au complet. » Hors de Nomad, il ne reste que le socle (agent Nomad, ansible-pull qui
  l'installe, systemd, sshd, Docker, Tailscale et Headscale) et les pièces maison en attente de leur remplaçant (issue
  citée). Les agents par machine sont des jobs system, Hermes un job contraint au VPS, le reste d'officiel des jobs
  avec une vraie limite de CPU. Inventaire, raisons et ordre : docs/NOMAD_PARTOUT.md. Remplace les quatre catégories
  d'exception de [R-18] point 2 ; test hors_nomad_exception (ci/regles/hors_nomad_reclasses.txt ne fait que descendre).
- [F-28] Ocyan 19/12 07:04Z : « avant d'ajouter quoi que ce soit au registre, il faut s'assurer que ce soit le meilleur
  de sa catégorie. » Une fiche nouvelle (numéro au-dessus de 583) sans comparaison du marché écrite est refusée par la
  CI ; détail et format : docs/RAPPELS.md [R-25].
- [F-30] Ocyan 19/12 19:05Z, le socle fondateur EN SERVICE passe avant tout : « Je comprends tout ce que tu me dis, ça
  fait extrêmement de sens. Mais moi, j'ai dépassé. Le stade de Reels qui sortent et qui vendent. J'ai arrivé à tout
  faire manuellement moi-même. Sauf que là, je suis rendu à l'étape d'avoir un système qui le fait à ma place. C'est
  pas ça le vrai blocage. Le blocage, c'est qu'on n'est même pas capable d'avoir les modules en service qui vont
  m'aider à atteindre les modules que je veux pour faire des Reels de qualité. [...] Pour arriver aux modules qui
  produisent du contenu, faut que les modules fondateurs qui permettent le bon fonctionnement de n'importe quel
  système soient capables d'être installés. » Jamais « mesurer les Reels d'abord » : le socle de [F-17], fondateurs de
  [F-19] en tête, passe EN SERVICE avant tout module de production.
- [F-31] Ocyan 19/12 18:37Z : « Le VPS, la tour, c'est différent. C'est le VPS qui était étouffé. La tour est chez moi et
  j'ai pas d'hébergeur qui étouffe mon CPU. » Une limite posée pour le VPS (plafond de CPU, priorité basse) ne
  s'applique jamais à la tour ni aux portables : chaque machine a sa limite et sa raison ([F-18]). Le plafond de 20 %
  et la priorité Nice 19 copiés du VPS sur la tour le 17/12, jamais approuvés, sont retirés (PR 594, test
  passage_tour_priorite).
- [F-32] Ocyan 19/12 19:10Z : « Puis mets à jour tes fichiers que tu écris parce que enlève les informations qui sont
  périmées, qui te mélangent. Parce que c'est quand tu ne te gardes pas à jour puis qu'il y a des compressions que là,
  ça fuck tout. » Une information périmée sort des documents le jour même où elle change : une seule version de
  chaque règle, la version remplacée est supprimée ou réduite à une ligne d'historique qui renvoie à la règle en
  vigueur, jamais laissée à côté. Les anciens chiffres d'une règle ne restent qu'entre « » comme mots d'Ocyan.
  conftest:policy/docs refuse tout ancien plafond du VPS (« VPS sous 25 % », « VPS sous 30 % », « écart sous 30
  points ») écrit hors de « » dans docs/*.md, CLAUDE.md et AGENTS.md.
