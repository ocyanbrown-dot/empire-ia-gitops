# DÉCISIONS d'Ocyan : ce qui est tranché ne se redemande pas

[R-32] Avant de poser une question à Ocyan, chercher ici. Si le sujet y est, appliquer la décision, sans la reposer.

- Ses mots font une décision ; un choix technique pris sous [D-37] est écrit à part, comme choix de session. La plus récente gagne et remplace l'ancienne
  ici le jour même ([F-32]).
- [D-37] 21/12 15:36, **approbation générale** : « Je donne une approbation maintenant. Pour tout. Et c'est terminé. Je dis oui pour que je me fasse plus demander aucune approbation. » (dit à voix haute). Le travail des modules, les réglages et les choix techniques sont décidés par la session, sans question, avec le choix le plus sûr quand il peut se défaire, puis écrits ici.
- Limites de [D-37], toujours demandées au moment où l'étape arrive : payer, effacer pour de bon, publier ou envoyer en son nom,
  installer sur son ordinateur personnel, tout ce qui demande son mot de passe ou sa connexion (sudo compris). Aucune ligne de
  ce fichier ne vaut oui pour ces étapes.
- [D-43] 28/12, **consentement total et permanent ; le système dit de lui-même ce qui se passe** : « Je te le donne. Tu dois arrêter de dire que tu n'as pas mon approbation quand je t'ai dit que tu l'as pour toujours pour tout ce qu'il faut. » Aussi : « il faut tuer et supprimer pour de bon tout ce qui contredit, tout ce qui peut être périmé. » Précise [D-37] : appliquer, changer, SUPPRIMER (config, infrastructure, modules, texte périmé ou contradictoire), durcir la CI et poser une règle sont consentis sans redemander ; « effacer pour de bon » de [D-37] ne vise désormais que les DONNÉES et les SAUVEGARDES (jamais détruites). Les seules limites qui restent : données et sauvegardes ; les services TABOU (Hermes, GLM, traefik, claude-rc) ; et les gestes personnels de [D-37] (payer, publier ou envoyer en son nom, son ordinateur personnel, son mot de passe ou sa connexion). INTERDIT d'inventer une autre catégorie réservée (« gouvernance », « ça t'appartient », « c'est en ton nom ») pour se freiner : dire « je n'ai pas ton OK » hors de ces limites est le réflexe-frein que cette décision abolit. Corollaire « une seule réalité » : aucun état ni compte de module n'est écrit à la main nulle part ; il est calculé et la CI le refuse (policy/registre/charte.rego règle 0 pour le registre JSON ; extension aux docs en prose à poser).
- « registre N » = lignes de docs/REGISTRE_MODULES.md réglées par la décision. La CI refuse qu'une de ces lignes soit encore
  écrite « en attente » (test `decision_deja_prise`). Les autres lignes : colonne « Décidé par » du
  registre. Ce qui attend vraiment sa réponse : docs/A_TRANCHER.md, et rien d'autre.
- Nouvelle réponse d'Ocyan : une ligne ici par PR le jour même, et la question sort de A_TRANCHER.md.
- Heures de Toronto. Dépôt public : rien de personnel ici, ces décisions-là vont dans empire-ia-journal.

## Modules gardés, ajoutés ou remplacés
- [D-01] 15/12 18:50, **claude-code-router et instagram-account-mcp : oui**. « je dis OK. ajoute ». Remplace la proposition de les retirer. (registre 171, 179, 229)
- [D-02] 15/12 18:50, **chaque service numérique qu'il utilise a son MCP** : l'officiel, sinon fastmcp (« je prend fastmpc », 19:18), sinon CLI-Anything. « TOUT services numérique que j'utilise je les veux en mpc d'une manière ou d'une autre ». Ses connexions restent ses gestes. (registre 176, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252)
- [D-03] 15/12 19:04, **osquery entre, Langfuse reste, promptfoo et Phoenix sortent**. « je veux osquery. on garde langfuse ». (registre 60, 62, 112, 212)
- [D-04] 15/12 19:04, **CrewAI et smolagents sortent**, Hermes délègue lui-même (preuve au lot 4). « si tu es sur à 200% OK ». (registre 63, 68, 198)
- [D-05] 15/12 19:52, **Agent Skills, juge Langfuse, jeux de tests, DSPy + GEPA : oui**. « OK met a jour la liste si pas fait ». (registre 258, 259, 260, 261)
- [D-06] 15/12 20:25, **zéro perte, Onyx, TruffleHog, OpenBao, Scrapling : oui** (anti-robot de Scrapling éteint). « OK je veux tout » ; « OUI ». Crawl4AI et Firecrawl, comparés à Scrapling, ne reviennent pas. (registre 267, 268, 269, 270, 271, 272, 275, 276, 277, 278, 279, 280)
- [D-07] 16/12 12:13 et 12:53, **choix des modèles et des compétences : vLLM Semantic Router et le natif de Hermes**. « bat les couilles tant que tout est mis en service », en réponse à la comparaison. (registre 51, 73, 306, 307, 308, 309, 310, 311, 312, 313, 314, 315)
- [D-08] 16/12 12:13, **gitleaks reste ; réglages des appareils par Ansible, posés une fois**. « GOOD JE PREND ». (registre 9, 303, 305)
- [D-09] 16/12 12:53, **CLI-Anything, Windows-MCP, icm-architect, gpt-researcher, verification-before-completion : oui**. « met tout se qui faut en service dès que possible » ; « OUI ABSOLUMENT ». icm-architect ne restructure que sur son oui. (registre 69, 318, 319, 320, 321, 322)
- [D-10] 16/12 13:53, **onWatch, Falco, Prefect en tirage et son cache, bpftune (VPS et tour, réglage du noyau compris) : oui**. « GÉNIAL JE VEUX TOUT ». (registre 284, 326, 327, 328, 329, 330)
- [D-11] 16/12 14:21, **atop, node_exporter, models.dev, 2e vérification de Gatus : oui**. « OUI À TOUT ». (registre 331, 332, 333, 334)
- [D-12] 16/12 14:31 à 16:59, **veille (Horizon, RSSHub, changedetection.io), Hermes Desktop, Glance, Beszel, Molecule, ansible-lint, ntfy, healthchecks, Prefect Automations, CrowdSec, Netdata (journaux et SMART), passage root : oui**. « prend le meilleure » ; « tu as mon OK » ; « je dis oui! » ; « OK pour tout ». (registre 74, 264, 336, 337, 338, 339, 341, 342, 343, 344, 345, 346, 348, 349, 350, 351, 352, 353, 354)
- [D-13] 17/12 09:20, **Sloth, Prometheus, Alertmanager, blackbox_exporter : oui**. « OUI AJOUTE MAIS MET LES EN SERVICE LIVE UP ». Le format natif de Sloth remplace OpenSLO (18/12 13:13, « j'ai dit oui à tout »). (registre 355, 356, 357, 358, 359)
- [D-14] 17/12 13:11 à 18:06, **exportateurs Prefect et StatsD, Graphiti à côté de Honcho, Mitogen, github-mcp-server : oui**. « je dis oui a tout » ; « GO » ; « génial. je le veux ». (registre 78, 241, 362, 363, 364, 365)
- [D-15] 18/12 13:13, **Backstage sur la tour avec PostgreSQL, Tech Insights et toutes ses extensions : oui**. « j'ai dit oui à tout ». (registre 155, 227)
- [D-16] 19/12 02:35, **squelette : cache par le sens de LiteLLM, BERTopic, DeepEval, GEPA : oui** ; Hermes aligné sur sa référence officielle, un écart à la fois. « Je dis oui à tout ». (registre 52, 285, 286, 288, 289, 531, 584)
- [D-17] 19/12 00:36 à 11:01, **cache LVM, alertmanager-to-github, cAdvisor, serveur MCP de Prometheus, zram : oui**. « Oui, ajoute-le » ; « Je dis oui pour C Advisor » ; « je dis oui aux deux ». (registre 367, 582, 583, 585, 586)

## Modules écartés ou retirés
- [D-18] 15/12 18:31, **31 propositions du 15/12 approuvées en bloc** (rejets et retraits ; données gardées ; le remplaçant prouvé d'abord, [F-05]). « pour les choses que je n'ai pas répondu à précisemment considère que j'approuve ». (registre 18, 21, 30, 75, 80, 81, 83, 84, 85, 86, 87, 88, 91, 92, 111, 113, 122, 123, 127, 128, 129, 133, 145, 161, 192, 195, 214, 217, 222, 224, 225, 273, 300, 304)
- [D-19] 15/12 18:50, **jeton Claude dans GitHub et compilateurs de traces : écartés** tant que l'officiel fait autant. « c good » ; « c'est correct ». (registre 93, 107)
- [D-20] 15/12 00:34 à 16:24, **écartés par lui** : Mem0 et Qdrant (« Oui, arrête Mem0 »), jeton Cloudflare restreint (« ça me convient tkt »), skipDangerousModePermissionPrompt. (registre 57, 94, 95, 197, 209)
- [D-21] 19/12 11:01, **audit-doctrine, strangler-executeur, faire-un-reel.py, eau_cause.py retirés**. « je dis oui aux deux ». (registre 140, 143)

## Règles qui répondent d'avance à une question
- [D-22] 21/12 01:08, **LLM local sur les processeurs : permis** quand il part de Nomad et se répartit sur les appareils, sous les plafonds de [F-18]. « si un llm est partie depuis nomad et que le llm utilise équitablement tous les appareils, je n'ai pas de problème a ce que ça utilise les processeurs ». Remplace « pas de llm sur le processeur de la tour » (15/12). Un LLM posé sur une seule machine reste refusé. (registre 66, 96)
- [D-23] 19/12 19:22, **modèles d'embeddings et de classement : permis partout**. « ma règle c'est pas de LLM comme qwen, glm ou petit modele. le reste c good ». (registre 120)
- [D-24] **Porte LLM unique** : agentgateway devant, LiteLLM derrière avec ses caches, voir [F-23]. Remplace le retrait de LiteLLM du 16/12. TensorZero attend sa carte des fonctionnalités, pas une réponse d'Ocyan. (registre 23, 27, 103, 121, 149, 163, 164, 165, 166, 167, 168, 169, 170, 172, 265)
- [D-25] **Pièce maison : elle sort**, son module officiel prouvé d'abord, voir [F-22] et [F-05]. 20/12 23:03 : « en temps normal on veut exterminer tout le homemade pour que du officiel ». Le choix du remplaçant est un travail de session, pas une question. (registre 25, 26, 45, 48, 54, 76, 77, 125, 130, 132, 134, 135, 136, 137, 139, 144, 146, 147, 150, 151, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 210, 211, 213, 215, 216, 218, 219, 220, 221)
- [D-26] **Entre deux modules pour le même travail : le meilleur module officiel de sa catégorie**, comparaison écrite, voir [R-25]. Remplacer une copie, un projet arrêté ou un module non officiel par l'officiel ne se demande pas. (registre 64, 72, 153, 157, 175, 181, 183)
- [D-27] **Toutes les options d'un module décidé sont allumées**, sauf celles qu'il éteint, voir docs/REGLES_PRODUCTION.md. (registre 283, 295, 301)
- [D-36] 16/12 12:57, **GLM : toujours glm-5-3-flash-uncensored, par Ghost**, jamais le gros modèle sans sa demande. « ATTENTION a bien utiliser glm flash et non le gros modele ». (registre 24, 323)
- [D-28] 20/12 20:35, **tout service officiel passe en job Nomad**, l'ancien retiré après la preuve, données gardées ; ansible-pull revient en job périodique Nomad. « TOUT doit être un job nomad… donc tout ce qui ne l'est pas, ça dégage et ça reprend depuis nomad ». StackStorm suit cette règle. Voir [F-27]. (registre 31)
- [D-29] 19/12 17:03, **ansible-pull reste arrêté** jusqu'à la fusion de chaque poussée manuelle et sa reprise machine par machine. « Faudra pas oublier non plus de réactiver Ansible Pull au bon moment ».
- [D-30] 20/12 01:20 et 01:54, **répartiteur Nomad des sessions, NFS sans le VPS : oui**. « j'accepte et je donne mon consentement ». (registre 589)
- [D-31] 19/12 19:39, **un module en service est obligatoire, sans contournement**. « Il faut le rendre impossible… une seule route, tunnel ».
- [D-32] 19/12 16:59, **une session neuve par module**, qui s'occupe aussi de ses dépendances ; jamais de nouveau travail dans une session déjà ouverte. « chaque session a un seul module ».
- [D-33] 20/12 13:49, **consigne de A à B** : fichier, ligne et changement exacts, sans exploration. « au lieu de chercher dans le voisinage on sait où on s'en va ».
- [D-34] 20/12 16:15, **quota Claude : on travaille jusqu'à la coupure**, sans pause à 98 %. « on arrête pas a 98% on travail jusqu'à ce qu'on puisse plus ».
- [D-35] 19/12 19:54, **toutes les machines à l'heure de Toronto**. « tous les appareils du système soit sur le même fuseau que moi ».

## Choix techniques pris par une session sous [D-37] (21/12)
Pas ses mots : des choix qui peuvent se défaire, qu'il change d'une phrase.
- [D-38] **Écartés** : Keep (Alertmanager regroupe déjà), exo (une copie du modèle par machine, en job Nomad, suffit : [D-22]), Build Your Own Radar (Tech Radar de Backstage), Voyager, ProactiveAgent et LatentMAS (code de recherche), registre MCP officiel (se consulte en ligne), REA Growth (socle d'abord, [F-30]), rote (BERTopic et le cache de Prefect), OpenEvolve (GEPA), Kingfisher (TruffleHog), tenacity et pybreaker (reprises de Prefect et de Nomad, rien de maison : [F-22]). (registre 33, 82, 156, 174, 182, 194, 196, 274, 282, 287, 292, 298, 299)
- [D-39] **Pris** : la règle Semgrep « appel sans clé », Datasette en lecture seule sur une copie, UpSnap sur la tour, Vale pour le glossaire, sur les fichiers touchés seulement. Chacun entre par [R-25]. (registre 266, 294, 297)
- [D-40] **Réparation automatique** ([D-37]) : ruff, ansible-lint et shellcheck d'abord, puis Aider, puis mini-swe-agent. OpenHands sort une fois ce remplacement prouvé. (registre 65, 253, 254, 255, 256, 257)
- [D-41] ([D-37]) **aide** sort une fois Falco et osquery prouvés ; données gardées. (registre 46)
- [D-42] **On ne change rien** ([D-37]) : WhatsApp de Hermes reste comme il est (l'API officielle demanderait un compte à lui) ; MeshCentral n'est pas installé (il demanderait un agent sur son ordinateur personnel). (registre 49, 296)
- [D-44] ([D-37]) **canari-claude-rc passe du pilote exec au pilote docker**, limites dures gardées (cœur réservé, mémoire plafonnée). Ocyan avait dit oui le 19/12 à exec avec limites dures pour claude-rc et son canari ; claude-rc y reste. Raison : exec recopiait environ 14 Go sur son portable à chaque passage (#821). (registre 5)

## Déjà tranché dans les fichiers de règles
Ordre du travail : [F-17], [F-19], [F-30], en parallèle [F-25]. Plafonds de CPU : [F-18]. Pause des sessions lancées par Hermes :
[R-04]. Vérifications de la CI : [R-28]. Serveurs Nomad : [R-29]. Copies des données : [R-30]. PROBATION compte comme terminé :
docs/CHARTE_STATUTS.md. GLM, argent et Hermes : docs/REGLES_PRODUCTION.md.
