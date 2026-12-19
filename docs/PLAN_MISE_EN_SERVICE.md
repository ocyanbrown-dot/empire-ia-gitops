# Plan de mise en service de tous les modules (v4, 18/12/2026, 17:05 ET)

Demande d'Ocyan, 18/12 20:40Z : « Je veux un plan concret MAINTENANT qui calcul et considère tous les facteurs vers
l'objectif qui est la mise en service de tous les modules. » Puis 20:46Z : « pas oublier de complètement exterminer tous
les modules maison. J'en veux plus un seul, même pas un. Je veux 0. »

Qui fait quoi : les chantiers exécutent, le socle fondateur d'abord ([F-30]), en parallèle tout ce qui n'attend pas une
étape antérieure ([F-25]). Hermes lit ce plan par FOCUS [F-20]. Personne n'écrit un niveau à la main : les niveaux se
lisent dans Prometheus (empire:module:niveau, charte v2) ; les chiffres datés du 18/12 ci-dessous sont de l'historique. Ce plan ne
coupe pas le périmètre : Ocyan a refusé le 17/12 21:45Z de geler ou de réduire le registre.

Sources lues le 18/12 entre 15:25 et 16:05 ET : `etat/vrai_compte.txt` (15:25), `etat/eau.txt` (15:40 et 16:04),
`etat/squelette.txt` (15:18), `etat/gatus_rouges.txt` (15:37), `etat/delais.txt`, `etat/empire_gitops.prom`,
`etat/pieces_maison.md` (14:48), `etat/disques.json` (17/12 09:31), `docs/SLO_MODULES.json`, l'API des PR de GitHub,
les notes de la session GitOps. Les calculs sont refaits à partir de ces fichiers ; ils se périment dès qu'ils changent.
Relu par un agent neuf sans contexte le 18/12 vers 16:10 ET ; ses 15 remarques sont prises en compte ou réfutées
(section 11).

## 0. En bref

1. **Où on en était le 18/12 :** 21 modules EN SERVICE sur 212 décidés (15:25 ET), selon l'ancien compteur maison,
   retiré le 19/12 ([R-09] fait) ; le compte vivant est empire:modules:par_niveau dans Prometheus. L'étape 1 commence donc par un état zéro vérifié.
   Sur les 191 qui restent, 28 sont des pièces maison : elles ne se mettent pas en service, elles sortent par leur
   remplaçant. Il reste 163 modules à prouver, plus 61 approuvés sans fiche et 219 que personne n'a encore décidés.
2. **Ce qui manque, compté dans les fiches des 163 :** 627 morceaux de travail, dont 162 sondes de SLO, 127 sondes de
   santé, 118 canaris, 115 démarrages prouvés et 88 requêtes osquery. C'est ce travail de mesure, plus que
   l'installation, qui fait la distance.
3. **L'ordre :** étape 1, l'état zéro vérifié, puis les fondateurs (Prometheus, Sloth, Backstage + Tech Insights,
   [F-19]) avec les modules dont dépend leur propre mesure ou leur placement (Headscale, Tailscale, autossh, osquery,
   Docker, Nomad, ansible-core) ; étape 2, le reste du socle ; étape 3, la chaîne des Reels ; étape 4, le reste ;
   étape 5, les fiches à écrire et les modules à décider.
4. **Les fenêtres de preuve se chevauchent :** parmi les 163, 80 se prouvent sur un jour et 23 sur une semaine. En
   série stricte, ces attentes s'additionnaient (au moins 80 jours plus 23 semaines). Ocyan 18/12 21:24Z, décision 1 :
   « OUI JE DIS OUI » : un seul module en travail, et le suivant commence pendant que le précédent se prouve. Il ne
   reste en série que le travail ; un module qui rate sa preuve repasse en tête.
5. **Ce qui bloque à date fixe ou par une étape d'Ocyan :** 59 des 163 passent par la porte LLM. Ocyan 18/12 21:21Z :
   tout se branche sur Claude au lieu de GLM, avec une bascule facile vers GLM quand il le veut. Une fois cette voie
   Claude prouvée, ces 59 modules n'attendent plus la semaine Ghost (vide jusqu'au lundi 21/12 06:00 ET) ; leur limite
   devient le quota Claude, lu en direct. 32 attendent une étape d'Ocyan, chez eux ou en amont. 79 n'attendent ni l'un ni
   l'autre ; 39 de ceux-là n'ont aussi aucun module en amont à prouver d'abord.
6. **Le VPS n'a plus de marge :** à 16:04 ET, le travail des services était à 35,4 % pour un plafond de 30 %, avec une
   pointe à 62 % à 15:46. Chaque module ajouté sur le VPS doit d'abord retirer de la charge.
7. **Zéro maison :** 4 compteurs suivis, objectif 0 pour chacun : 7 pièces actives, 294 fichiers dormants, 44 scripts
   de colle dans le dépôt, 58 lignes maison du registre (28 décidées, 30 marquées « maison »). Chaque pièce a son
   module officiel et l'étape où elle sort (section 6).
8. **Avant chaque installation, les pannes connues :** une étape obligatoire lit d'avance les issues GitHub, les notes
   de version et la doc de dépannage du module, pour sa version figée, et transforme chaque panne qui nous concerne en
   réglage et en test rouge avant d'installer (base d'erreurs connues, section 5.1, [R-15]).
9. **Décisions d'Ocyan :** 12 au départ, chacune avec une recommandation (section 9) ; la 1 (oui, 18/12 21:24Z) et
   la 2 (rien de maison pendant la construction, 21:34Z) sont prises, 10 restent, la 3 en tête.
10. **Rien de maison pendant la construction ([F-22]) :** aucun code de nous ne fait de travail. Restent les fichiers
   de réglage des modules officiels, les flux Prefect qui ne font qu'enchaîner des modules officiels, et les tests de
   preuve. Les 4 extensions qu'on gardait (flux des Reels, contrôle des visages, garde de sortie de Hermes, lecteur
   Prometheus de Tech Insights) passent dans le compteur maison ; leur remplaçant est en section 6.5.
11. **La carte des fonctionnalités ([R-17]) :** chaque module décidé reçoit la liste complète de ses fonctionnalités,
   lue dans sa doc officielle, avec ON ou OFF. Avant de chercher un nouveau module ou de déclarer un trou, on regarde
   d'abord si un module qu'on a déjà fait le travail. Elle se fait en parallèle, dans le dépôt seulement (section 5.3).

## 1. Où on en est (mesuré à 15:25 ET)

| niveau de la charte | modules décidés |
|---|---|
| 5 EN SERVICE | 21 |
| DÉGRADÉ (Graphiti, 364) | 1 |
| 4 RÉPOND | 41 |
| 3 DÉMARRÉ | 12 |
| 2 INSTALLÉ | 12 |
| 1 DÉCIDÉ seulement | 125 |
| **total décidé** | **212**, dont 28 pièces maison |

Hors des 212 (docs/SLO_MODULES.json, 581 lignes) : 61 « approuvé, fiche à écrire », 219 « non décidé », 59 écartés par
Ocyan, 30 lignes « maison ».

Les 21 comptés EN SERVICE : ansible-pull (16), Prefect serveur (19), worker Prefect de la tour (20), fraîcheur de la
jauge quota (26), Gatus (28), Langfuse (34), ntfy (74), Renovate (98), restic (268), Prefect pull (328), node_exporter
(332), Prefect Automations (348), format natif Sloth (355), Sloth (356), Prometheus (357), Alertmanager (358),
blackbox_exporter (359), budget de bascule_quota dans agentgateway (360), garde du message final kanban (361),
prometheus-prefect-exporter (362), statsd_exporter (363).

Trois doutes sur ce compte, à lever par l'état zéro de l'étape 1 :
- **L'eau, c'est Nomad** ([R-10]) : Nomad (42) est seulement DÉMARRÉ. Le module compté (328) est Prefect pull. Et à
  15:37 ET la sonde `slo-eau-alertes` était rouge (2 alertes de brûlure actives), alors que [R-08] dit que la preuve de
  l'eau se lit dans ces alertes.
- **Le compteur est déclaré faux par [R-09]** : il donne EN SERVICE quand la sonde Gatus du SLO est verte, sans comparer
  la mesure au seuil de la fiche.
- **Langfuse (34)** est compté EN SERVICE, mais sa mission comprend l'import, et la sonde `langfuse-import` est rouge.

Progression lue dans les relevés successifs de `vrai_compte.txt` : 11 EN SERVICE le 17/12 à 16:26, 18 le 18/12 à 01:48,
20 à 14:16, 21 à 15:25. Gatus : 145 sondes vertes sur 178 à 15:37 ET.

## 2. Ce qui manque, module par module

Pour chaque module décidé, la charte demande dans l'ordre : requête osquery dans la fiche (niveaux 2 et 3 mesurés),
installation par un rôle, démarrage, sonde de santé Gatus (niveau 4), sonde de SLO lue par Prometheus et Sloth
(niveau 5), et un canari traité de bout en bout pour les types garde, secours et événementiel.

Règle de comptage : un morceau compte s'il manque pour passer au niveau suivant. La requête osquery ne compte que pour
les modules encore au niveau DÉCIDÉ (165 fiches décidées n'ont aucune requête osquery, mais celles des modules déjà
prouvés plus haut par une sonde ne bloquent rien). Les 28 pièces maison ne comptent pas : elles sortent par leur
remplaçant.

| morceau manquant (163 modules) | nombre |
|---|---|
| sonde de SLO (règle Sloth, lue par Prometheus, puis Gatus) | 162 |
| sonde de santé Gatus | 127 |
| canari (types garde, secours, événementiel) | 118 |
| démarrage prouvé | 115 |
| requête osquery dans la fiche | 88 |
| installation par un rôle (requête osquery présente, rien sur les machines) | 16 |
| réparer un SLO raté (Graphiti) | 1 |
| **total** | **627** |

Seuls 22 modules décidés ont aujourd'hui une sonde de SLO nommée dans leur fiche et 14 une sonde de canari. Le détail
par module, avec ce qu'il attend, est dans l'annexe.

## 3. L'ordre, calculé sur les dépendances

Méthode : le champ `depend_de` de chaque fiche est lu et relié aux autres modules décidés par leurs noms (Gatus,
Prometheus, maillage, Nomad, Prefect, agentgateway, Langfuse, GLM, Hermes, Docker, osquery, etc.). Les boucles sont
trouvées (algorithme de Tarjan), puis les modules sont rangés pour qu'aucun ne passe avant ce dont il dépend, sauf les
dépendances directes, prises dans la même étape (permis, Ocyan 18/12 01:48Z). Le lien par les noms peut se tromper ;
une dépendance fausse se corrige dans la fiche, puis le calcul se refait.

### 3.1 Les boucles

7 groupes de modules dépendent les uns des autres. Le plus gros porte toute la mesure : Prometheus (qui dépend de
node_exporter et du maillage), Gatus (de Prometheus et d'autossh), Prefect (des workers et du tunnel 4200),
prometheus-prefect-exporter, node_exporter, autossh, Headscale, Tailscale, osquery et Docker (qui fait tourner les
conteneurs et que osquery mesure). Tout le reste du registre (205 modules) est en aval de ce groupe. 5 de ses 10
modules sont comptés EN SERVICE ; les 5 autres non : Headscale (37, RÉPOND), osquery (112, RÉPOND), Tailscale (38,
DÉMARRÉ), autossh (21, DÉMARRÉ), Docker (124, DÉMARRÉ). La preuve des fondateurs repose donc sur 5 modules non prouvés :
ils passent en étape 1.

Autres boucles : ansible-core et ansible-pull ; agentgateway et GLM ; Graphiti, Honcho et honcho-ollama ;
Cloudflare Tunnel et mcp-duet ; LiteLLM et son cache Redis ; Langfuse et statsd_exporter.

### 3.2 Les modules qui en débloquent le plus

| module | niveau | modules en aval |
|---|---|---|
| Headscale (37), Tailscale (38), autossh (21), osquery (112), Docker (124) | 4, 3, 3, 4, 3 | 205 chacun |
| onWatch (326) | 2 | 82 |
| GLM flash (24), agentgateway (169) | 1, 4 | 80 |
| Semgrep, pre-commit, Actions (53) | 1 | 72 |
| ansible-core (100) | 2 | 68 |
| Hermes (1) | 4 | 44 |
| LiteLLM (23), cache Redis (103) | 4, 1 | 17 |

### 3.3 Les étapes

L'ordre suit Ocyan : le socle, puis la chaîne des Reels, puis le reste (17/12 21:46 et [F-17]), les fondateurs en tête
([F-19]). Dans chaque étape : d'abord ce qui n'attend ni la porte LLM ni une étape d'Ocyan, puis les modules qui en
débloquent le plus, puis ceux qui sont le plus près du niveau 5. Les deux dernières colonnes ne comptent pas les pièces
maison.

| étape | modules | déjà comptés EN SERVICE | pièces maison | passent par la porte LLM | attendent une étape d'Ocyan |
|---|---|---|---|---|---|
| 1 Fondateurs et leur chaîne de mesure | 15 | 6 | 0 | 0 | 0 |
| 2a Porte LLM et cache | 18 | 0 | 3 | 10 | 6 |
| 2b Langfuse (évaluateurs, appels répétés, jeux de tests, juge, DSPy) | 6 | 0 | 0 | 6 | 0 |
| 2c Garde de quota et GLM | 6 | 0 | 3 | 2 | 0 |
| 2d Prefect et Nomad (l'eau) | 14 | 0 | 2 | 0 | 2 |
| 2e Maillage | 2 | 0 | 0 | 0 | 1 |
| 2f Alertes et vérification | 12 | 0 | 1 | 0 | 3 |
| 2g Chaîne GitOps | 23 | 0 | 2 | 1 | 1 |
| 3 Chaîne des Reels | 24 | 0 | 0 | 13 | 8 |
| 4a Pièces maison du registre (sortent par leur remplaçant) | 17 | 0 | 17 | 0 | 0 |
| 4b Hermes, mémoire et agents | 30 | 0 | 0 | 22 | 7 |
| 4c Sécurité et sauvegardes | 11 | 0 | 0 | 2 | 1 |
| 4d Appareils, écran et outils | 19 | 0 | 0 | 3 | 3 |
| 5 Fiches à écrire (61) et modules à décider (219) | 280 | - | - | - | décision d'Ocyan |

Les étapes 2a à 2g suivent l'ordre du socle donné par Ocyan le 17/12 21:46, qui commence par « LiteLLM porte + cache ».
18 des 30 modules de 2a à 2c passent par la porte LLM. Depuis le 18/12 21:21Z (Ocyan : tout sur Claude, bascule facile
vers GLM), ils n'attendent plus la semaine Ghost dès que la voie Claude est prouvée ; cette voie (bascule 25, porte 169,
claude-code-router 171) passe donc en tête de 2a. Tant qu'elle n'est pas prouvée, faire passer 2d à 2g avant 2a à 2c
reste proposé, pas décidé : décision 12.

## 4. Étape 1 en détail

Ordre : l'état zéro vérifié, vérifier toutes les fonctions des fondateurs comptés EN SERVICE, prouver les 5 modules de
leur chaîne de mesure, puis Nomad et ansible-core (dépendances directes de Backstage et du Tech Radar), puis Backstage
+ Tech Insights.

| # | module | niveau | EN SERVICE veut dire (mission de la fiche) | preuve et sonde | pièce maison qui sort |
|---|---|---|---|---|---|
| - | état zéro vérifié | - | chacun des 21 modules comptés EN SERVICE est relu contre son seuil, sur les alertes de brûlure Sloth en fenêtre courte, pas sur la seule sonde verte | une ligne par module : seuil de la fiche, valeur lue, heure ; ceux qui ratent repassent au niveau prouvé | aucune |
| 357 | Prometheus | 5 | il collecte toutes ses cibles à chaque passage | `slo-prometheus` + canari blackbox ; chaque fonction allumée ou éteinte avec raison (`verite_fonctions_eteintes`) | aucune |
| 356, 355 | Sloth et son format natif | 5 | chaque objectif de `slo/` est chargé dans Prometheus avec ses alertes page et ticket | `slo-sloth`, `slo-sloth-specs` | les alertes `SloBudget*` écrites à la main dans `roles/verite/templates/regles_verite.yml.j2`, remplacées par celles que Sloth génère (la raison « impossibles en OpenSLO » ne tient plus depuis le format natif) |
| 358, 359, 332 | Alertmanager, blackbox_exporter, node_exporter | 5 | chaque alerte arrive sur ntfy ; chaque canari a une vraie réponse ; chaque machine donne ses mesures | `slo-alertmanager`, `slo-blackbox`, `slo-node-exporter` | `releve_gatus_ntfy.sh` (alertes de Gatus par son fournisseur ntfy natif) |
| 37 | Headscale | 4 | chaque paire de machines se joint par `tailscale ping` | sonde à poser `maillage-paires`, sur `etat/maillage.txt` de moins de 75 min | ruche-sentinelle, déjà retirée (PR 143) |
| 38 | Tailscale | 3 | chaque appareil joint les autres par ping et par son nom | sondes à poser : santé, puis `maillage-tailscale` | aucune |
| 21 | autossh prefect-vers-tour | 3 | sur le VPS, 127.0.0.1:4200 mène au serveur Prefect de la tour | sonde à poser `tunnel-prefect-vps` (200 et corps true chaque minute) | aucune ; retrait proposé dans `docs/A_TRANCHER.md` (décision 7) |
| 112 | osquery | 4 | ses requêtes listent ce qui tourne et toute pièce absente du registre est signalée | `preuve-osquery-vps`, `preuve-osquery-tour` + sonde à poser `osquery-canari` (fausse pièce maison posée chaque jour, à retrouver) | `suivi_pieces.py` et la marche de fichiers de l'inventaire maison : osquery devient le compteur A (section 6) |
| 124 | Docker | 3 | chaque conteneur attendu tourne sur sa machine | sonde à poser `docker-conteneurs-attendus` (table osquery `docker_containers`) | aucune |
| 42 | Nomad (l'eau, [R-10]) | 3 | la fiche : placement, découverte, relance ; preuve de l'eau par les alertes de brûlure Sloth en fenêtre courte ([R-08]) | sondes `nomad-leader-*`, `nomad-noeuds-prets` + SLO à poser | admission (45) et déport vers la tour (47), quand Nomad place le vrai travail |
| 100 | ansible-core | 2 | la version figée du venv officiel joue chaque passage | sonde à poser | aucune |
| 110 | Backstage | 1 | chaque module du registre est au catalogue, et Tech Insights refuse EN SERVICE à toute fiche incomplète | sonde à poser `backstage-catalogue` + fiche canari incomplète chaque jour | `compte_modules.py`, `outils/generer_registre.py`, la ligne 48 du registre : retirés seulement une fois Tech Insights EN SERVICE ([R-09]) |
| 227, 392, 393 | Tech Insights, PostgreSQL de Backstage, plugin Prometheus de Backstage | hors des 212 | fiches à écrire (oui d'Ocyan du 17/12 14:20 : « OUI AJOUTE MAIS MET LES EN SERVICE LIVE UP ») | à écrire dans la fiche | idem 110 |
| 155 | Tech Radar de Backstage | 1 | chaque module apparaît sur le radar avec son verdict du dernier passage | sonde à poser `tech-radar` (données de moins de 35 min) | aucune |

Points connus avant de commencer Backstage :
- **Placement :** sur la tour, toujours allumée. Elle a environ 4,9 Gio de RAM libre (67,8 % de 15,1 Gio à 15:40 ET)
  et 25,9 Go de disque libre (17/12 09:31). Aucun chiffre officiel de RAM pour faire tourner une image Backstage déjà
  construite n'a été trouvé (la seule référence, Red Hat Developer Hub, recommande 16 Go pour une entreprise). L'image
  se construit dans GitHub Actions (gratuit sur un dépôt public, doc GitHub) et se tire de ghcr.io ; la RAM réelle se
  mesure au premier démarrage. Pas sur le portable : il quitte le pool sur batterie, et le calcul des niveaux doit
  tourner en tout temps.
- **Ce qui n'existe pas tout fait :** Tech Insights n'a pas de module prêt qui lit Prometheus ; il faut un « fact
  retriever » en TypeScript par l'extension officielle `techInsightsFactRetrieversExtensionPoint`. C'est du code
  d'extension : décision 2.

## 5. Étapes 2 à 4

La liste complète, module par module, est dans l'annexe. Règles d'exécution pour chaque module :
1. Lire la fiche ; si un champ dit « à définir », écrire la fiche d'abord. Puis la base d'erreurs connues du module
   (section 5.1), avant toute installation.
2. Test rouge puis vert ([F-16], [R-07]) pour tout code ; une sonde Gatus nouvelle se teste par son échantillon fautif.
3. Rôle Ansible, rôles touchés seulement ([R-06]) ; placement par Nomad selon la place libre aux plafonds ([F-18]).
   Sur le VPS, chaque ajout retire d'abord autant de charge qu'il en apporte (section 7.2).
4. Sonde de santé, sonde de SLO (règle Sloth), canari ; toutes les fonctions et extensions allumées, ou éteintes avec
   raison écrite. Un canari qui appelle un modèle compte dans le quota (Claude par défaut, GLM après bascule) : le
   moins souvent possible.
5. La pièce maison que le module remplace sort dans le même lot, une fois le module prouvé EN SERVICE ([F-17]).
6. Le module suivant commence dès que celui-ci a fini son travail, pendant sa fenêtre de preuve (décision 1, Ocyan
   18/12 21:24Z). Un module qui rate sa preuve repasse en tête, avant tout nouveau module.

### 5.1 Étape obligatoire avant chaque installation : les pannes connues

Ocyan 18/12 21:21Z : « how is it called when a module knows every "issues" encountered with a repo to avoid doing them
us as well [...] install the module from start to EN SERVICE without any bugs occuring, blocages, errors ». Noms
officiels : base d'erreurs connues (Known Error Database, gestion des problèmes d'ITIL 4), analyse pré-mortem, et
AMDEC (analyse des modes de défaillance, de leurs effets et de leur criticité ; FMEA, norme IEC 60812).

Pour chaque module, avant le premier changement sur une machine :
1. **Version figée :** celle du rôle (`defaults/main.yml`, `requirements.yml`, `skills-lock.json` ou l'image).
2. **Lire, avec github-mcp-server** (serveur MCP officiel de GitHub, déjà posé sur le VPS par le rôle
   `coordination_github`), ou l'API REST de GitHub par `gh api` pour une session Claude Code :
   - les issues ouvertes et fermées du dépôt du module (`search_issues`) : étiquettes bug, regression, breaking, puis
     les mots de notre installation (Ubuntu 24.04, systemd, Docker, Windows, Nomad, la version figée, chaque fonction
     ou extension que l'on allume), en commençant par les plus commentées ;
   - les notes de version de notre version jusqu'à la dernière (`list_releases`) : changements cassants, pannes connues ;
   - la doc officielle de dépannage, de mise à niveau et la FAQ du module ;
   - les failles connues de la version figée par Trivy (module 114).
3. **Trier :** garder chaque panne qui touche notre machine, notre version ou une fonction que l'on allume (on les
   allume toutes, donc on en hérite de plus). Noter pour chacune la gravité, la probabilité et la difficulté à la voir
   venir, de 1 à 5 (AMDEC) ; l'ordre suit leur produit.
4. **Transformer :** chaque panne gardée devient un réglage dans le rôle, posé avant l'installation, et un test rouge
   qui la reproduit ou la détecte (pytest, vérification Molecule ou échantillon fautif d'une sonde Gatus), selon
   [F-16] et [R-07].
5. **Écrire :** `docs/erreurs_connues/<module>.md` sur le modèle `docs/erreurs_connues/MODELE.md`, dans la même PR que
   l'installation : sources lues (requêtes, intervalle de versions, pages), nombre d'issues lues, une ligne par panne.
6. **Tenir à jour :** chaque panne rencontrée ensuite s'y ajoute avec sa cause ; chaque montée de version proposée par
   Renovate relit l'intervalle de notes de version avant la fusion.

Limite, dite franchement : cette lecture réduit les pannes, elle ne les supprime pas toutes. Une panne que personne n'a
encore signalée reste possible ; c'est la sonde de SLO et le canari qui la verront. Coût : une lecture par module,
faite par la session qui installe (un appel de modèle à un moment clé, comme le veut le squelette). Contrôle en CI :
un nouveau rôle n'entre pas sans son fichier `docs/erreurs_connues/<rôle>.md` (test `erreurs_connues`).

### 5.2 Cas particuliers déjà connus

- **Porte LLM (2a) :** 10 modules décidés ont des missions qui s'excluent (« chaque appel de modèle passe par lui ») :
  LiteLLM (23, 52), agentgateway (169), Bifrost (164), Agent Router (166), TensorZero (167), Kong (168), new-api (170),
  Higress (172), claude-code-router (171). Une seule porte peut tenir cette mission : décision 3.
- **Nomad trois serveurs (290), portables Ubuntu (302), SMART des portables (353) :** la fiche de 290 demande un 3e
  serveur toujours branché, un portable du père sous Ubuntu ; le portable d'Ocyan ne l'est pas. Ils attendent [R-02].
- **Modules qui lancent des sessions Claude** (claude-tache 146, Claude Code + Remote Control 5, contrôle d'admission 45,
  délestage 316) : la pause du kanban ([R-04], `max_spawn: 0`) dure « jusqu'à tous les modules EN SERVICE ». Ils ne
  peuvent pas se prouver pendant la pause : décision 10.
- **Modèles sur la tour** (honcho-ollama 195, embeddings de Honcho 120, Graphiti 364, vLLM Semantic Router 306) : la règle
  dit « aucun LLM sur le CPU de la tour ». Ce sont des modèles d'embeddings et de classement, pas des LLM de génération,
  mais la règle ne le dit pas : décision 11.
- **Chaîne des Reels (3) :** [F-11] (corrigé le 19/12 17:56Z) : chaque pièce maison remplacée par son officiel. Le chemin est l'ordre en 14 points de
  `audit-production/inventaire_modules_production.md` (ce qui a vendu d'abord). Le premier Reel réel demande : une
  porte LLM qui répond (Claude par défaut, GLM par bascule), la génération Higgsfield ou RunPod avec le OK d'Ocyan par lot et son
  coût estimé avant (estimation officielle de Higgsfield), puis MediaPipe pour le texte hors des visages. Les modules
  cadencés de la chaîne (sonde `plancher-reels-jour` : au moins 6 Reels prêts par jour) ne se prouvent qu'avec cette
  production. Aucun coût n'est estimé dans ce plan : le premier lot de l'étape 3 le chiffre.

### 5.3 La carte des fonctionnalités, menée en parallèle ([R-17])

Ocyan 18/12 21:37Z : « Il suffit d'être assez proche des modules qu'on a déjà, puis de savoir exactement toutes les
fonctionnalités que les modules qu'on a déjà font vraiment. D'où l'importance de savoir toutes les fonctionnalités d'un
module. » Puis 21:38Z : « Mais remplace pas la tâche existante. Fais ça en parallèle pour qu'on puisse garder un bon
rythme. Une bonne vitesse de croisière ».

- Pour chaque module décidé, un fichier `docs/fonctionnalites/<module>.md` (modèle `MODELE.md`) : la version figée,
  les sources officielles lues pour cette version, une ligne par fonctionnalité, option, extension ou plugin officiel,
  avec ON, OFF (raison écrite et qui l'a décidé), À ACTIVER ou SANS OBJET, et la pièce maison que chacune peut
  remplacer. La règle de toutes les fonctions actives (Ocyan 16/12 21:08, 18/12 18:13Z) se lit dans cette colonne.
- Une fois Backstage EN SERVICE, chaque carte est liée à la fiche du module dans le catalogue (annotation de
  documentation de catalog-info) ; le fichier du dépôt reste la source.
- Avant de chercher un nouveau module ou de déclarer un trou, on lit les cartes. Un travail qu'aucun module qu'on a ne
  fait va ensuite à la recherche d'un module officiel ([F-22] : « tout existe »).
- Ce travail touche le dépôt seulement (lecture de doc et écriture de fichiers), jamais une machine : il ne compte pas
  comme un deuxième module en travail ([F-17], décision 1). Il passe par lots de PR, dans l'ordre des étapes.
- Fait le 18/12 : Prefect, Prometheus (avec Alertmanager, blackbox_exporter, node_exporter), Backstage, Hermes Agent et
  MediaPipe, les modules des extensions. Ce qu'elles ont trouvé est dans la section 6.5. Ensuite : le reste de
  l'étape 1, puis l'étape 2, une carte par module avant son installation (elle accompagne l'étape 5.1).

## 6. Zéro maison : 4 compteurs, objectif 0

Ocyan 18/12 20:46Z : « J'en veux plus un seul, même pas un. Je veux 0. » Chaque pièce sort dans le lot de son module
officiel, une fois ce module prouvé EN SERVICE ; elle n'est jamais retirée sans suite ([F-05], [R-01]).

Ce qui compte comme maison, décision 2, Ocyan 18/12 21:34Z : « durant la construction du système (en ce moment) rien
qu'on a créer nous même n'est valide. tout simplement parce que: they know better. notre système aura le droit de
faire du homemade lorsqu'il sera mature et compétent. en ce moment ce n'est pas le cas. » ([F-22]). Lecture appliquée
ici, à corriger par Ocyan si ce n'est pas son sens :
- **maison :** tout code écrit par nous qui fait un travail (calcul, décision, traitement), qu'il soit un script, un
  plugin, un crochet, un « fact retriever » ou la logique d'un flux ;
- **pas maison, parce que ces fichiers ne font aucun travail à la place d'un module :** les fichiers de réglage d'un
  module officiel, dans le format que ce module impose (YAML, HCL, règles Prometheus et Sloth, sondes Gatus, Colang,
  app-config de Backstage, rôles Ansible et gabarits qui posent ces réglages) ; un flux Prefect qui ne fait
  qu'enchaîner des modules officiels, sans logique propre (Ocyan 21:36Z : « Mais Prefect... Et Prometheus... C'est
  officiel, ça, non? ») ; les tests de preuve exigés par [F-16] ;
- un travail pour lequel on n'a pas encore trouvé de module attend : on cherche d'abord dans la carte des
  fonctionnalités (section 5.3), puis dehors. On ne l'écrit pas nous-mêmes (Ocyan 21:36Z : « tout existe »).

| compteur | valeur | où il se lit | objectif |
|---|---|---|---|
| A. pièces maison qui tournent | 7 au relevé de 14:48 ET (toutes sur le VPS), plus celles que l'inventaire ne voit pas (masque de mcp-duet, sonde mcp-natif-sonde, porte 5799) | `etat/pieces_maison.md`, puis osquery (112) une fois EN SERVICE | 0 |
| B. fichiers maison que rien ne lance | 294 sur le VPS (tour : 0 actif ; portable : 4 fichiers, tous livrés par le dépôt) | `etat/pieces_maison.md` | 0 |
| C. scripts de colle dans le dépôt | 44 dans `ci/regles/pieces_depot.txt`, dont 33 posés sur les machines au relevé de 14:48, y compris les 3 extensions de la section 6.5 ; les 2 `essai_*.sh` sont des tests et passent sous `tests/`, et un flux Prefect ne reste que s'il n'enchaîne que des modules officiels | test `pieces_depot_listees` | 0 |
| D. lignes maison du registre | 58 : 28 décidées (section 6.3) et 30 marquées « maison » (163, 198 à 225, 301) | `docs/SLO_MODULES.json` | 0, chacune remplacée par son module |

L'inventaire a un angle mort : il cherche des fichiers dans des dossiers connus. Il a classé `porte.py` « rien ne la
lance » alors que la porte 5799 répond (sonde `porte-sante` verte), et il ne voyait pas le masque de mcp-duet. Le
compteur A passe donc à osquery (étape 1), avec un canari qui pose chaque jour une fausse pièce à retrouver.

### 6.1 Les pièces actives

| pièce | ce qu'elle fait | module officiel | étape |
|---|---|---|---|
| `~/.config/empire/gatus_pointer.sh` | pousse les battements des tâches vers Gatus | API native des sondes externes de Gatus, appelée par la ligne `ExecStartPost=`/`OnFailure=` de chaque unité (curl ou TwiN/gatus-cli) : aucun script | 2f |
| `~/.hermes/agent-hooks/garde_main.py` | gardes de Hermes | OPA (open-policy-agent/opa), déjà désigné | 4a |
| `~/.hermes/agent-hooks/jev_pre_llm.py` | avant chaque appel : intention, urgence, demande destructive, preuve d'un « c'est fait », date et heure | NVIDIA NeMo Guardrails (NVIDIA/NeMo-Guardrails, 7,4k étoiles lues le 31/10), rails d'entrée branchés au crochet de Hermes ; alternative Guardrails AI (déjà décidé, 186 et 335). La preuve et la date restent des actions déclarées dans ses rails | 4a, décision 5 |
| `~/.hermes/scripts/ottoo/scripts/recolte_stats.py` | relève les stats de chaque Reel publié (API Graph de Meta) | connecteur Airbyte source-instagram (flux media et media_insights), lancé par PyAirbyte depuis Prefect ; demande le jeton Meta (étape d'Ocyan) | 3, décision 5 |
| `~/.hermes/scripts/ottoo/scripts/reglages_appris.py` | classe heures, mots et accroches par médiane de vues | Evidence (evidence-dev/evidence, 7,1k étoiles lues le 30/10), requêtes SQL versionnées sur DuckDB | 3, décision 5 |
| `~/empire-ia/scripts/controle_comptes.py` | contrôle | Gatus : REMPLACÉE au suivi, reste à arrêter | 2f |
| `~/empire-ia/scripts/gabarit_brief.py` | brief de tâche à 4 cases, refusé si une case manque | GitHub Issue Forms (`.github/ISSUE_TEMPLATE/*.yml`, `validations: required`) ; une issue créée par l'API passe à côté du formulaire, donc la même règle se vérifie aussi en CI | 2g, décision 5 |
| masque de mcp-duet (`generer_masque.py`) | cache les secrets lus par le connecteur | gitleaks (PR 170, en ombre ; bascule après preuve) | en cours (session GitOps) |
| `mcp-natif-sonde` | sonde du contrat du connecteur | MCP Inspector --cli (36) | 2f |
| porte 5799 (`porte.py`) | liste d'appelants et coupe-circuit | agentgateway (169) et ses politiques | 2a |

### 6.2 La colle du dépôt (44 scripts)

| scripts | travail | module officiel |
|---|---|---|
| `compte_modules.py`, `suivi_pieces.py` | niveaux de la charte, suivi des pièces | Backstage Tech Insights + osquery (étape 1) |
| `roles_a_jouer.py` | ne rejouer que les rôles touchés | dorny/paths-filter dans GitHub Actions (3,4k étoiles), qui passe les rôles touchés en `--tags` |
| `delais.py` | délais DORA | Apache DevLake (3,2k étoiles) ; lourd (MySQL + Grafana) pour la RAM de la tour : décision 5 |
| `eau_mesure.py`, `eau_cause.py`, `swap_cause.py` | CPU par machine et cause par processus | règles d'enregistrement Prometheus + collecteur `process` de windows_exporter ; `eau_cause.py` (CPU par unité systemd) : cAdvisor, règle service_systemd:cpu:coeurs (oui d'Ocyan 19/12 06:14Z, PR #288) (vérifié le 19/12 : systemd_exporter ne collecte plus ce CPU depuis 0.6.0, process-exporter regroupe par nom et n'a plus de commit depuis le 21/04/2025, docs/PIECES_MAISON.md) ; `swap_cause.py` : ncabatoff/process-exporter (2,2k étoiles) |
| `bascule_glm.py`, `budget_passerelle.py`, `garde_ghost.py`, `glm_consommation.py` | bascule et budgets GLM | agentgateway (budgets par appelant) + onWatch + claude-code-router |
| `diag_chaine.py`, `pret_7h.py` | diagnostic de la chaîne | Prefect (états des runs) + Gatus |
| `appel_mcp.py`, `questions_ocyan.py` | issues GitHub | github-mcp-server + étiquette `question-ocyan` lue par l'API |
| `empire-falco-bilan.py.j2` | bilan Falco | sorties natives de falcosidekick (Prometheus, ntfy) |
| `releve_gatus_ntfy.sh`, `preuves.sh.j2` | preuves et alertes | alertes natives de Gatus (fournisseur ntfy) et sondes externes |
| `empire-gitops-racine.sh.j2` | passage root | unité systemd qui lance `ansible-pull` directement |
| `restic-sauvegarde.sh.j2` | sauvegarde | creativeprojects/resticprofile (1,5k étoiles) : horaires, rétention, check, crochets, métriques |
| `automations_prefect.py`, `deployer_flux.py` | automations et déploiements Prefect | `prefect.yaml` + `prefect deploy`, ou PrefectHQ/terraform-provider-prefect (ressource `prefect_automation` sur Prefect libre) |
| `nomad-alimentation.sh.j2` | portable hors du pool sur batterie | aucun module officiel : commande native `nomad node eligibility -self` lancée par l'événement d'alimentation (Planificateur de tâches Windows, `ConditionACPower=` de systemd sous Ubuntu) |
| `masque_gitleaks.py`, `fuites_depot.py` | secrets | gitleaks et TruffleHog appelés directement |
| `models-dev.sh.j2` | table des prix | téléchargement déclaré dans l'unité (pas de script) |
| `preuve_passage.py`, `preuve_graphiti.py`, `canari_prefect.py`, `canari_final_kanban.py`, `flow_canari_garde.py` | preuves et canaris | conditions de Gatus sur l'API de chaque module, requêtes POST de canari de Gatus, sondes blackbox |
| `appels_repetes.py`, `squelette.py` | appels répétés | Langfuse (traces, groupes) + cache Prefect |
| `juge_fiabilite.py` | juge des Reels | évaluateurs Langfuse + juge calibré (259) |
| `controle_visages.py` | texte sur un visage | section 6.5 : évaluateur juge de Langfuse sur les images du rendu, ou masque de visage MediaPipe natif de ComfyUI |
| `empire-garde-sortie/__init__.py` | garde de sortie de Hermes | section 6.5 : garde dans la porte LLM (rails de sortie de NeMo Guardrails, ou gardes `post_call` de LiteLLM) et contrat de fin du kanban de Hermes |
| `flux_reel.py`, `hermes/*.sh`, `essai_*.sh` | flux des Reels, tâches cron de Hermes, essais | section 6.5 pour le flux ; tâches cron natives de Hermes (`no_agent`), webhook de Hermes réveillé par Alertmanager, horaires de `prefect.yaml` ; les essais passent sous `tests/` (pytest) |

### 6.3 Les 28 lignes maison décidées du registre

Elles sortent par leur remplaçant, dans l'étape de ce remplaçant : bascule GLM (25) et porte 5799 (27) par agentgateway
et claude-code-router ; admission (45) et déport vers la tour (47) par Nomad et les limites du pool eau ; registre (48)
par Backstage ; routeur sémantique (51) par vLLM Semantic Router (306) ; CAPA (54) par les issues GitHub ; 45 minuteries
(76) une par une, avec le oui d'Ocyan ; jev (132) par NeMo Guardrails ou Guardrails AI ; routeur_modeles (133) par
claude-code-router et models.dev ; crochet_fond (134) et contradicteur (135) par les compétences de Hermes (258) et les
jeux de tests Langfuse (260) ; pointer.sh (136), coeur-veille (137) et minuteurs battants (151) par les sondes externes
natives de Gatus ; gate_heartbeat (138) par Alertmanager qui appelle l'API de Hermes ; heartbeat-ame (139) garde sa
tâche cron native de Hermes et perd son script de garde (même remplaçant que 138) ; audit-doctrine (140) par Conftest
(158) ; règles 31 à 33 de SOUL.md (141) et socle/doctrine-quota (142) par les règles chargées depuis le dépôt ;
strangler-executeur (143) par osquery et Backstage ; cerveau_entite (144) par Honcho (3) ; GARDE CoVe (145) par
Guardrails AI (335) ; claude-tache (146) par `claude --cloud` ; bureau.ps1 (147) par Windows-MCP (319) ; verifier-live
(148) par un serveur MCP généré depuis l'API de Gatus (251) ; budget_glm (149) par onWatch (326) et les budgets
d'agentgateway (360) ; chemin critique (150) par les dépendances des flux Prefect.

Les 30 lignes marquées « maison » (agent_crewai.py, mem0_service.py, langfuse-import et les autres) suivent le même
chemin : chacune reçoit son remplaçant dans la colonne de `docs/PIECES_MAISON.md`, puis sort.

### 6.4 Les 294 fichiers dormants

Rien ne les lance. Ils sortent par une archive restic vers la tour, relue, puis par leur retrait déclaré dans le dépôt.
Les mots d'Ocyan couvrent ce retrait : 17/12 14:01 (« les supprimer pour toujours ») et 18/12 20:46Z. Un fichier
dormant n'est retiré qu'après avoir vérifié qu'aucune unité, tâche cron ou crochet de Hermes ne le cite.

### 6.5 Les 4 extensions, maison depuis la décision 2, et ce qui les remplace

Remplaçants acceptés par Ocyan 18/12 22:02Z : « OKAY. je dis oui. on arrangera ça avec le squelette » (le coût d'un
appel de modèle par rendu pour le juge des visages sera réduit par le squelette).

Recherche du 18/12 (pages officielles lues ; les étoiles sont celles des copies lues, à la date entre parenthèses) et
cartes des fonctionnalités de la section 5.3. « Config seule » veut dire : aucun code de nous, seulement les réglages
du module.

| extension | ce qui fait ce travail en config seule | modules qu'on a déjà | ce qui reste à trouver ou à prouver | étape |
|---|---|---|---|---|
| lecteur Prometheus de Tech Insights (prévu pour remplacer `compte_modules.py`) | aucun « fact retriever » Prometheus n'existe, ni officiel ni communautaire. Le calcul passe ailleurs : les 5 niveaux de la charte s'écrivent en règles d'enregistrement Prometheus (DÉCIDÉ et INSTALLÉ par des séries posées par Ansible, DÉMARRÉ par le collecteur systemd de node_exporter, RÉPOND par `probe_success`, EN SERVICE par la fiche, Sloth et le canari). Backstage les affiche par fiche avec le plugin Prometheus de Roadie (`@roadiehq/backstage-plugin-prometheus` v3.0.0, RoadieHQ/roadie-backstage-plugins, 344 étoiles le 01/10, annotations `prometheus.io/rule` et `prometheus.io/alert`). La fiche complète se vérifie en CI par Conftest (158) ; Tech Insights garde ses 3 retrievers intégrés (titre, description, tags, propriétaire, TechDocs) et ses contrôles jsonfc en YAML | Prometheus, Sloth, Backstage, Conftest, node_exporter | les unités `--user` vues par le collecteur systemd (à vérifier), un exporter osquery officiel (aucun trouvé : INSTALLÉ passe par Ansible en attendant), la fin du fichier texte `vrai_compte.txt` | 1 |
| garde de sortie de Hermes (`empire-garde-sortie`, et les gardes d'entrée `jev_pre_llm.py`, `garde_main.py`) | Hermes Agent (NousResearch/hermes-agent, 263,7k étoiles le 16/11) n'a pas de garde de sortie en config : ses crochets `transform_llm_output` et `pre_llm_call` sont des plugins Python, ses crochets shell en YAML ne couvrent que `pre_tool_call`. En config seule, la garde se pose dans la porte LLM : rails de sortie de NVIDIA NeMo Guardrails (NVIDIA/NeMo-Guardrails, 7,4k étoiles le 31/10, v0.24.1, config.yml et Colang, mode passerelle `proxy.yaml`), ou gardes `post_call` de LiteLLM dans config.yaml (BerriAI/litellm, 61,3k étoiles le 15/10, v1.106.6 : Presidio, modération OpenAI, Guardrails AI). Dans Hermes, en config : `approvals.deny`, `approvals.mode`, `command_allowlist` et le contrat de fin par PR du kanban | LiteLLM (23), agentgateway (169), Guardrails AI (335), Hermes Agent | la garde ne voit que ce qui passe par la porte : il faut d'abord la voie Claude prouvée par la porte (décisions 3 et 12). Les contrôles « promesse sans preuve » et CoVe deviennent un rail de sortie NeMo (un appel de modèle par réponse, à mesurer pour le squelette) ; Guardrails AI demande un `config.py` Python, donc à écarter tant que [F-22] tient | 2a, puis 4a |
| contrôle « jamais de texte sur un visage » (`controle_visages.py`) | aucun outil ne le fait en config seule. MediaPipe s'utilise par son API, donc par du code. Deux voies avec des modules qu'on a : un évaluateur juge de Langfuse (langfuse/langfuse, 36,1k étoiles le 20/10), réglé dans l'interface, qui accepte des images (pas la vidéo : le flux attache des images du rendu à la trace par le SDK officiel) ; ou la détection de visage MediaPipe native de ComfyUI (Comfy-Org/ComfyUI, 143,5k étoiles le 27/10), qui sort des masques de visage, sur RunPod (dépense, OK d'Ocyan par lot) | Langfuse et son juge calibré (259), ComfyUI, RunPod | ComfyUI n'a ni OCR natif ni comparaison texte contre visage dans ses nœuds intégrés (seulement des nœuds communautaires) ; le juge Langfuse coûte un appel de modèle par rendu. Recommandation : le juge Langfuse, prouvé par un canari (une vidéo avec du texte sur un visage, chaque jour) | 3 |
| flux Prefect des Reels (`flux_reel.py`) | Prefect est officiel : un flux qui ne fait qu'enchaîner des modules officiels reste. Permis : le `@flow`, le cache INPUTS, les résultats persistés, les reprises, `run_deployment`, l'horaire et la pause `suspend_flow_run(wait_for_input)` pour le oui d'Ocyan avant publication. Maison, donc confié à un module : les statuts écrits à la main (Prometheus, Sloth, Backstage), le choix de la machine selon la charge (Nomad), les relevés de ressources (workers Prefect `--with-healthcheck`), l'appel de commandes (prefect-shell), les fichiers d'état (exporter et artefacts Prefect), l'état du quota Claude (Langfuse). Une autre voie existe en config seule : Kestra (kestra-io/kestra, 30,2k étoiles le 06/11, flux YAML, Apache-2.0) ; n8n, déjà décidé, a des flux en JSON | Prefect, Nomad, Langfuse, prefect-shell, n8n | rien n'est touché sur la chaîne actuelle ([F-11]) : le flux est refait dans l'étape 3, chaque étape confiée à son module ; la CI vérifie qu'un flux ne contient que des appels de modules | 3 |

## 7. Capacité mesurée et goulots

### 7.1 Débits mesurés

| mesure | valeur | source |
|---|---|---|
| PR fusionnées | 134 du 16/12 19:00Z au 18/12 20:11Z, 5,25 par heure en moyenne, 72 le 18/12 | API des PR GitHub |
| Barrières CI par commit | médiane 383 s, 9 sur 10 sous 612 s ; Molecule prend environ 330 s | `etat/delais.txt`, 34 commits du 18/12 de 08:32 à 15:13 ET |
| Commit vers appliqué | médiane 632 s, 9 sur 10 sous 839 s | même échantillon |
| Valide vers appliqué sous 5 min | 43 commits sur 87 depuis le début (49 %) | `etat/empire_gitops.prom` |
| Passages ansible-pull réussis | 47 sur 89 depuis le début (53 %) ; 33 sur 34 depuis 08:32 ET | `etat/empire_gitops.prom`, `etat/delais.txt` |
| Modules comptés EN SERVICE gagnés | +10 en 23 h (11 le 17/12 16:26, 21 le 18/12 15:25) | relevés de `vrai_compte.txt` |
| Un module avec son travail de mesure (l'eau) | environ 13 h et 36 PR dont le titre parle de l'eau ou de sa mesure (de 02:12 à 15:25 ET) | notes de la session GitOps, titres des PR |

Aucune date de fin n'est donnée : le débit dépend des décisions de la section 9 et des fenêtres de preuve.

### 7.2 Machines

| machine | CPU (pire relevé de 15:36 à 16:04 ET) | plafond ([F-18]) | marge | RAM et disque |
|---|---|---|---|---|
| VPS | services 35,4 % à 16:04 (total 37,7 %), pointe 62,0 % à 15:46 | 30 % | aucune : au-dessus du plafond à 16:04 | RAM 33,1 % de 7,8 Gio ; swap 74,9 % ; disque 37,0 Go libres (17/12) |
| tour | 25,6 à 30,9 % | 85 % | environ 54 points | RAM 67,6 % de 15,1 Gio (environ 4,9 Gio libres) ; disque 25,9 Go libres (17/12) |
| portable | 3,4 à 24,4 % (8 cœurs) | 85 %, sur secteur seulement | environ 60 points | RAM 49,2 % de 31,7 Gio (environ 16 Gio libres) ; disque 85,1 Go libres (17/12) |

Sur le VPS, il n'y a plus de place : un module qui ajoute de la charge au VPS doit d'abord en sortir autant (vers la
tour ou le portable, par Nomad). Sur la tour, la RAM et le disque limitent les services lourds (Backstage, Onyx,
DevLake), pas le CPU.

### 7.3 Goulots, du plus coûteux au moins coûteux

1. **Fenêtres de preuve.** Parmi les 163 modules à prouver, 80 se prouvent sur un jour (battements de 24 à 26 h),
   23 sur une semaine, 59 sur une heure ou moins (Sloth lit sa fenêtre courte de 5 min), 1 sur 30 jours sans fenêtre
   courte. En série, ces attentes s'additionnaient à au moins 80 jours plus 23 semaines ; depuis la décision 1 (Ocyan
   18/12 21:24Z), elles se chevauchent. Ce qui reste : un module ne compte EN SERVICE qu'à la fin de sa fenêtre, et
   chaque module qui rate sa preuve repasse en tête.
2. **Le travail de mesure :** 627 morceaux (section 2). L'eau a pris environ 36 PR parce qu'il a fallu construire sa
   mesure (portable, causes des pointes, plafonds).
3. **Le VPS au plafond :** chaque ajout sur le VPS doit retirer de la charge d'abord (section 7.2).
4. **La porte LLM :** 59 modules passent par elle. Ocyan 18/12 21:21Z : « branche tout a hermes/claude au lieu de
   hermes/glm avec possibilité de facilement faire un switch lorsqu'on veut sans aucun problème ». Tant que la voie
   Claude n'est pas prouvée, ces modules attendent ; ensuite, c'est le quota Claude qui limite (point 8). Les canaris
   qui appellent un modèle consomment ce quota : la sonde GLM passait toutes les 30 min (222 appels du 14 au 18/12,
   `etat/squelette.txt`), et chaque nouveau canari s'y ajoute.
5. **Étapes d'Ocyan :** 32 modules (comptes, jetons, achat, portables du père, portable allumé avec sa session).
6. **Coût d'une application :** un changement de documents rejoue 6 rôles entiers (le 18/12 de 14:04 à 14:12 ET, la
   session SSH a pris 22,5 % du CPU du VPS) ; Molecule prend environ 5,5 min de chaque passage de CI.
7. **Pas de travail réel :** 0 tâche lancée et 0 Reel prêt aujourd'hui ; les modules qui comptent des résultats réels ne
   peuvent pas se prouver sans production (section 5).
8. **Quota Claude :** il n'est pas lisible d'ici ; il se lit en direct (règle d'Ocyan du 16/12) avant chaque lot ; à
   98 ou 99 %, la passation vers GLM se prépare (règle du 15/12), sauf avant lundi 06:00 ET. Avec tout le système sur
   Claude, deux consommations sont à séparer :
   - **les appels des machines** (Hermes, crochets, sondes, canaris) : c'est ce que le squelette retire. Ocyan 18/12
     21:24Z : « grâce au squelette la plupart des appels seront exterminé ». Mesuré dans `etat/squelette.txt` : la
     porte est passée de 3 619 à 7 028 appels par jour du 12 au 17/12 à 404 le 18/12 jusqu'à 15:18 ; il reste 714 groupes
     d'appels répétés à changer en code ou à servir par le cache (0 servi par le cache Prefect à ce jour) ;
   - **le travail de la session qui installe** (lire les pannes connues, écrire rôles, sondes et tests) : le squelette
     ne le retire pas ; c'est lui qui pèse le plus pendant la mise en service. Ce plan ne le chiffre pas encore : la
     session GitOps note le quota lu avant et après chaque module dans son rapport, et le plan reprend la moyenne.
9. **Pannes extérieures :** GitHub a refusé les connexions vers 14:57 ET le 18/12 ; les minutes d'Actions étaient
   épuisées le 18/12 à 09:19Z, réglé en rendant le dépôt public (Actions gratuit sur un dépôt public, doc GitHub).

## 8. Leviers qui accélèrent sans briser une règle

| levier | ce qu'il change, chiffré | qui décide |
|---|---|---|
| L1. Un module en travail, les modules finis se prouvent pendant ce temps | l'attente des fenêtres (au moins 80 jours plus 23 semaines en série) ne s'additionne plus : seul le travail reste en série | décidé : oui (Ocyan 18/12 21:24Z) |
| L2. Un changement de documents ne rejoue que les tâches qui copient ces documents | supprime 6 rôles rejoués par PR de documents (environ 8 min et jusqu'à 22,5 % du CPU du VPS) | déjà prévu par la session GitOps |
| L3. Molecule seulement sur les rôles touchés (dorny/paths-filter) | réduit la partie Molecule (environ 330 s) d'une PR qui ne touche pas de rôle ; gain réel à mesurer sur 10 PR | session GitOps |
| L4. La voie Claude prouvée d'abord, puis les modules de la porte LLM | 59 modules débloqués ; en attendant, 79 modules n'attendent ni la porte ni Ocyan, dont 39 sans amont à prouver d'abord | Ocyan l'a demandé le 18/12 21:21Z ; l'ordre est la décision 12 |
| L5. Les étapes d'Ocyan en une seule séance | 32 modules débloqués d'un coup au lieu d'interruptions au fil de l'eau | Ocyan (décision 6) |
| L6. Sondes, requêtes osquery et canaris écrits par famille de modules, sans toucher aux machines | les 627 morceaux se préparent sans attendre que chaque module ait son tour | Ocyan (décision 9 bis : c'est du travail en parallèle, que [R-08] interdit aujourd'hui) |
| L7. Charge sortie du VPS et services lourds placés par Nomad sur la tour, le portable sur secteur, puis les portables du père | rend de la place au VPS ; environ 16 Gio de RAM libre sur le portable contre 4,9 sur la tour | placement Nomad ([F-17]) ; portables du père : étape d'Ocyan |
| L8. Image Backstage construite dans GitHub Actions | aucune construction sur la tour ; seule l'image tourne | session GitOps |

## 9. Décisions qui reviennent à Ocyan

1. **« Un module à la fois » pendant la fenêtre de preuve : DÉCIDÉ, oui.** Ocyan 18/12 21:24Z : « OUI JE DIS OUI ».
   Un seul module en travail ; dès que son travail est fini et qu'il est en train de se prouver, le suivant commence.
   Si sa preuve échoue, il repasse en tête.
2. **Ce qui compte comme « maison » : DÉCIDÉ, rien de maison pendant la construction.** Ocyan 18/12 21:34Z :
   « rien qu'on a créer nous même n'est valide. tout simplement parce que: they know better. notre système aura le
   droit de faire du homemade lorsqu'il sera mature et compétent. » Puis 21:36Z : « Prefect... Et Prometheus... C'est
   officiel, ça, non? [...] tout existe. » Ce qui reste, ce qui sort et ce qui remplace les 4 extensions : section 6
   et 6.5, [F-22]. Le jour où le système est « mature et compétent », c'est Ocyan qui le dit.
3. **La porte LLM unique : DÉCIDÉ, agentgateway devant, LiteLLM derrière.** Ocyan 18/12 22:02Z : « LA LA je suis tanner
   de se tournage en rond la. il faut tranché et arrêter d'y revenir tout le temps. » ([F-23]). agentgateway (169) garde
   la liste des appelants, les budgets par appelant et les gardes de requête et de réponse ; LiteLLM (23) fait le cache
   exact et sémantique, les alias qui font la bascule Claude et GLM, l'envoi à Langfuse et la garde de sortie
   (`post_call`, ou rails de NeMo Guardrails branchés sur cette chaîne). Bifrost (164), Agent Router (166), Kong AI
   Gateway (168), new-api (170) et Higress (172) sont écartés : la session GitOps les marque ainsi au registre, avec ses
   mots. TensorZero (167) attend sa carte des fonctionnalités, au cas où elle montre un travail que personne d'autre
   ne fait. On n'y revient plus.
4. **Tech Insights, PostgreSQL et plugin Prometheus de Backstage** (227, 392, 393) : DÉCIDÉ, rien à reposer. Ocyan
   l'a déjà dit le 18/12 18:13Z : « Donc, j'ai dit oui à tout. » (Backstage sur la tour avec PostgreSQL, Tech Insights,
   le plugin Prometheus et toutes ses extensions ; colonne `decide_par` de `docs/SLO_MODULES.json`). Reste du travail
   de la session : écrire leurs 3 fiches. Le plugin Prometheus est celui de Roadie (section 6.5).
5. **Les nouveaux modules officiels pour sortir le maison** (la prochaine à poser). Depuis [F-22], chacun ne se pose que
   par ses réglages : NVIDIA NeMo Guardrails (rails en YAML et Colang ; Guardrails AI demande un `config.py` Python),
   Airbyte source-instagram lancé par PyAirbyte depuis un flux Prefect d'enchaînement, Evidence (requêtes SQL
   versionnées), ncabatoff/process-exporter, creativeprojects/resticprofile, dorny/paths-filter, GitHub Issue Forms,
   PrefectHQ/terraform-provider-prefect, et Apache DevLake ou rien pour les délais DORA. Recommandation : oui à tous
   sauf DevLake, trop lourd pour la RAM de la tour ; `delais.py` attend alors un exporter officiel, cherché d'abord dans
   la carte des fonctionnalités de Prometheus et d'ansible ([R-17]).
6. **Les étapes d'Ocyan, en une séance :** installer Ubuntu sur les portables du père ([R-02], dès que l'eau est stable :
   `slo-eau-alertes` était rouge à 15:37 ET) ; jeton de l'app Meta ; connexions OAuth de Postiz (Instagram,
   Facebook, TikTok), YouTube Analytics et Onyx (Gmail, Drive, GitHub, Slack) ; jeton Shopify ; connexion DSers ;
   connexion Amazon Associates et identifiants de suivi ; compte healthchecks.io ; achat d'un onduleur USB (dépense) ;
   oui ou non pour chacune des 45 minuteries en pause (76).
7. **autossh (21) :** `docs/A_TRANCHER.md` propose de le retirer parce que le maillage relie déjà la tour. Recommandation :
   le garder jusqu'à ce que Headscale et Tailscale soient EN SERVICE, puis trancher.
8. **Les 72 propositions de `docs/A_TRANCHER.md`** (retraits et rejets proposés par Claude le 15/12) : toujours en attente.
9. **Les 219 modules non décidés et les 61 approuvés sans fiche.** Recommandation : la session écrit les 61 fiches
   (Ocyan les a déjà approuvés) ; les 219 lui sont présentés par lots d'une vingtaine, avec une recommandation par ligne.
   9 bis. **Préparer les mesures par famille (levier L6)** pendant qu'un module est en travail : recommandation, oui
   pour l'écriture des fiches, sondes et canaris dans le dépôt seulement, rien sur les machines.
10. **La pause du kanban ([R-04]) et les modules qui lancent des sessions Claude** (5, 45, 146, 316) : la pause dure
   jusqu'à « tous les modules EN SERVICE », donc ces modules ne peuvent jamais se prouver. Recommandation : lever la
   pause pour un seul module à la fois, le temps de sa preuve, avec `max_spawn: 1`.
11. **Modèles d'embeddings et de classement sur la tour** (120, 195, 306, 364) contre la règle « aucun LLM sur la tour ».
   Recommandation : écrire que la règle vise les LLM de génération et que ces petits modèles restent sur la tour ;
   sinon, les placer sur le portable sur secteur, ce qui les rend absents sur batterie.
12. **L'ordre du socle :** prouver d'abord la voie Claude (bascule, porte, claude-code-router), puis revenir à l'ordre du
   17/12 21:46. Tant qu'elle n'est pas prouvée, passer 2d à 2g avant le reste de 2a à 2c. Recommandation : oui.

## 10. Comment ce plan est suivi

- Mesures à chaque passage : `etat/vrai_compte.txt` (niveaux), `etat/pieces_maison.md` puis osquery (compteurs A et B),
  `ci/regles/pieces_depot.txt` (compteur C), `docs/SLO_MODULES.json` (compteur D, fiches), `etat/eau.txt`.
- Le plan se met à jour par PR quand une décision de la section 9 tombe ou quand une étape se termine ; la version et
  l'heure sont en tête.
- Test de CI `plan_mise_en_service` ([F-20], `ci/regles/regles.py`) : FOCUS cite ce plan, le plan garde les fondateurs
  dans l'ordre de [F-19], les 4 compteurs maison avec l'objectif 0, et ses sections de goulots et de décisions.
- Test de CI `porte_llm_unique` ([F-23]) : FOCUS garde la décision 3 avec les mots d'Ocyan, et le plan la marque
  tranchée.
- Test de CI `rien_de_maison` ([F-22]) : FOCUS garde la décision 2 avec les mots d'Ocyan, et le plan garde sa
  définition (section 6) et le remplaçant des 4 extensions (section 6.5).
- Test de CI `carte_fonctionnalites` ([R-17]) : la règle est dans RAPPELS, le modèle existe, et chaque carte a sa
  version figée, ses sources et ses sections.
- Test de CI `erreurs_connues` ([R-15]) : la méthode de la section 5.1 reste écrite, le modèle existe, et chaque rôle
  créé après la règle a son fichier `docs/erreurs_connues/<rôle>.md`.

Changements de la v4 (18/12 vers 17:05 ET) : décision 3 tranchée par Ocyan (22:02Z, [F-23]) ; remplaçants des 4
extensions acceptés (22:02Z) ; décision 4 déjà prise le 18/12 18:13Z, marquée ; décision 5 refaite selon [F-22].

Changements de la v3 (18/12 vers 17:10 ET) : décision 2 prise (rien de maison pendant la construction, [F-22]) ;
ce qui reste et ce qui sort (section 6) ; les 4 extensions et leur remplaçant (section 6.5) ; carte des fonctionnalités
en parallèle ([R-17], section 5.3, 5 premières cartes) ; décision 3 refaite avec la garde de sortie dans la porte.

Changements de la v2 (18/12 vers 16:50 ET) : voie Claude par défaut avec bascule facile vers GLM (Ocyan 21:21Z) ;
étape obligatoire des pannes connues avant chaque installation (section 5.1, [R-15]) ; décision 1 prise (Ocyan
21:24Z) ; quota Claude séparé entre appels des machines (squelette) et travail de la session ; décision 2 détaillée.

## 11. Relecture par un agent neuf (18/12 vers 16:10 ET)

Prises en compte : l'eau comptée sur Prefect pull au lieu de Nomad ; le compteur déclaré faux par [R-09] (état zéro) ;
les pièces maison retirées du travail de mesure ; les compteurs maison rendus cohérents (28 lignes décidées, 30 lignes
« maison », écart 44/33 expliqué) ; la pause du kanban (décision 10) ; les modèles sur la tour (décision 11) ; la marge
du VPS prise au pire relevé ; Nomad et ansible-core ajoutés à l'étape 1 ; l'ordre du socle rendu explicite (décision 12) ;
quota Claude, consommation de la semaine Ghost par les canaris, disque, coût de la chaîne Reel, placement de Backstage ;
chemin de la chaîne Reel ; levier L6 séparé (décision 9 bis) ; comptes « libres » et « étapes d'Ocyan » refaits avec
leur règle de comptage ; somme des fenêtres refaite.
Réfutée : « Nomad trois serveurs (290) a déjà ses trois machines ». Sa fiche demande un 3e serveur toujours branché,
un portable du père sous Ubuntu ; le portable d'Ocyan quitte le pool sur batterie.

## 12. Trous trouvés (règle [R-16], point 3)

Ocyan 18/12 21:31Z : le cycle « annoncer, puis corriger » doit être exterminé. Tout trou trouvé par une session ou par
Hermes s'écrit ici, par PR, avant d'être annoncé : heure, preuve mesurée, module officiel qui le règle, étape du plan.
Une cause non vérifiée n'entre pas ici : elle se vérifie d'abord (point 2). Les pannes connues d'un module, lues avant
son installation, vont dans docs/erreurs_connues/ ([R-15], section 5.1).

| trouvé | trou | preuve | module officiel qui le règle | étape |
|---|---|---|---|---|
| 18/12 09:19 ET | le compteur maison compte_modules.py donne EN SERVICE dès que la sonde Gatus du SLO est verte, sans comparer la mesure au seuil de la fiche | ansible-pull affiché EN SERVICE avec 20 % d'échecs pour un budget de 1 % ([R-09]) | alarmes de brûlure Sloth dans Prometheus, puis Backstage Tech Insights | 1 (fondateurs) |
| 18/12 09:19 ET | la fiche de Mitogen le cherche sur le mauvais hôte : il reste DÉCIDÉ alors qu'il vit sur la tour | vérificateur lu à 09:19 ET : « Mitogen : DÉCIDÉ » ([R-09]) | osquery (requête de la fiche corrigée) | 1 |
| 18/12 16:56 ET | le travail en cours du portable ne peut pas être figé au débranchement puis repris tel quel : la version libre de Nomad n'a aucun gel, et `nomad alloc pause` de la version payante arrête la tâche à horaire, il ne la fige pas | doc officielle de `nomad alloc pause` lue le 18/12 : « This feature requires Nomad Enterprise », « the task is halted » | Multipass (canonical/multipass) : le client Nomad du portable tourne dans une machine Ubuntu sur Hyper-V (Windows 11 Pro, etat/portable_wsl.txt) ; au débranchement `multipass suspend` garde la mémoire et l'état, au rebranchement `multipass start` reprend au même point ; déclenché par la tâche planifiée Windows sur l'événement Kernel-Power 105 (AcOnline) ; le bloc `disconnect` de Nomad (libre) garde le travail en attente au lieu de le relancer ailleurs. Attend le oui d'Ocyan (Hyper-V et Multipass posés sur son portable, un redémarrage) | 1 (l'eau) |
| 18/12 16:56 ET | Hermes n'a aucun accès MCP à Nomad : HashiCorp publie un serveur MCP pour Terraform, Vault et Consul, pas pour Nomad | recherche GitHub org:hashicorp mcp le 18/12 : terraform-mcp-server, vault-mcp-server, consul-mcp-server | kocierik/mcp-nomad (MIT, 61 étoiles, v0.4.0, poussé le 13/12) en mode `-read-only` avec un jeton ACL Nomad en lecture seule, branché dans les serveurs MCP de Hermes (rôle hermes_config) | 1 (l'eau) |
| 19/12 06:20Z | l'inventaire des pièces maison (rôle inventaire_maison) ne lit ni ~/empire-ia/vole ni /opt/porte : il compte 7 pièces actives alors que vole/routeur_semantique.py, vole/lot-*/pointer.sh, vole/mcp-duet/generer_masque.py et /opt/porte/porte_proxy.py tournent | etat/pieces_maison.md (relevé du 19/12 00:29, 7 actives) contre etat/swap_vps.txt (routeur_semantique.py, 1,37 Gio de swap) et etat/eau_cause_vps.txt (mcp-duet-masque 1,06 %, lot-*-pointer 0,31 % du VPS) ; défaut prouvé par tests/test_maison_familles_vole.py | le rôle Ansible inventaire_maison lui-même (racines vole/ et /opt/porte, dépôts officiels copiés écartés) ; à terme osquery (tables systemd_units et processes, registre 112) ; issue #19 | zéro maison (section 6) |
| 19/12 11:40 ET | le canari de la fiche 585 (serveur MCP du projet Prometheus) ne peut pas être une sonde Gatus : en v0.18.0, le transport HTTP garde une session (initialize puis appel d'outil), et Gatus n'envoie qu'une requête par sonde | code de v0.18.0 lu le 19/12 (pkg/mcp/server.go, NewStreamableHTTPHandler avec SessionTimeout) ; README de main : « The HTTP transport is stateless » (v0.19.0-rc.0 du 01/11/2026, pas encore stable) | le serveur lui-même en v0.19.0 stable (HTTP sans état) : sonde Gatus canari-prometheus-mcp qui envoie un appel d'outil query et lit la réponse ; d'ici là, le travail se lit dans l'objectif de Sloth slo/prometheus-mcp.yaml (appels réels de Hermes) | zéro maison (section 6), écart 2 de Hermes |

## Annexe : tous les modules décidés pas encore EN SERVICE, par étape

Colonnes : niveau lu à 15:25 ET ; ce qui manque selon la charte ; modules dont il dépend qui ne sont pas EN SERVICE ;
autres attentes (porte LLM, étape d'Ocyan). Les modules déjà comptés EN SERVICE de l'étape 1 restent listés pour l'état zéro
et la vérification de toutes leurs fonctions. Une pièce maison n'a aucune mesure à construire : elle sort par son
remplaçant.

### Étape 1 Fondateurs et leur chaîne de mesure (15 modules)

| # | module | niveau (15:25 ET) | ce qui manque | attend (amont pas EN SERVICE) | attend aussi |
|---|---|---|---|---|---|
| 357 | Prometheus (mesure, prometheus/prometheus) | EN SERVICE | rien (vérifier toutes les fonctions) | 37 | - |
| 332 | node_exporter (alerte quand la charge monte) | EN SERVICE | rien (vérifier toutes les fonctions) | 37 | - |
| 358 | Alertmanager (alertes vers ntfy, prometheus/alertmanager) | EN SERVICE | rien (vérifier toutes les fonctions) | - | - |
| 359 | blackbox_exporter (canaris HTTP, prometheus/blackbox_exporter) | EN SERVICE | rien (vérifier toutes les fonctions) | - | - |
| 356 | Sloth (compile les objectifs natifs en règles et alertes Prometheus... | EN SERVICE | rien (vérifier toutes les fonctions) | - | - |
| 355 | Sloth, format natif des objectifs (slok/sloth prometheus/v1) | EN SERVICE | rien (vérifier toutes les fonctions) | - | - |
| 37 | Headscale 0.29.8 | RÉPOND | sonde SLO | 38 | - |
| 38 | Tailscale (client) | DÉMARRÉ | sonde santé, sonde SLO | 37 | - |
| 21 | autossh prefect-tunnel-tour | DÉMARRÉ | sonde santé, sonde SLO | - | - |
| 112 | osquery, découverte sur chaque machine | RÉPOND | sonde SLO, canari | - | - |
| 124 | Docker Engine | DÉMARRÉ | sonde santé, sonde SLO | 112 | - |
| 42 | HashiCorp Nomad (serveur tour ; clients tour, VPS, portable ; job s... | DÉMARRÉ | sonde santé, sonde SLO, canari | 37 | - |
| 100 | ansible-core 2.21.7 (venv officiel pip) | INSTALLÉ | démarrage, sonde santé, sonde SLO | - | - |
| 110 | Backstage, catalogue de logiciels | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 42 | - |
| 155 | Plugin Tech Radar de Backstage | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 100, 110 | - |

### Étape 2a Porte LLM et cache (18 modules)

| # | module | niveau (15:25 ET) | ce qui manque | attend (amont pas EN SERVICE) | attend aussi |
|---|---|---|---|---|---|
| 51 | semantic-router (routeur_semantique.py) | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | - | - |
| 169 | agentgateway | RÉPOND | sonde SLO | 24 | porte LLM (voie Claude à prouver) |
| 23 | LiteLLM proxy (port 5798, service litellm-glm) | RÉPOND | sonde SLO, canari | 103, 169 | porte LLM (voie Claude à prouver) |
| 103 | Cache exact LiteLLM (Redis, conteneur redis-cache) | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO, canari | 23 | porte LLM (voie Claude à prouver) |
| 52 | LiteLLM router par coût + cache redis-semantic | RÉPOND | sonde SLO, canari | 23, 103, 169 | porte LLM (voie Claude à prouver) |
| 27 | Porte 5799 : liste d'appelants + coupe-circuit | RÉPOND | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 24, 169 | porte LLM (voie Claude à prouver) |
| 118 | Alias de modèles LiteLLM = point unique de bascule de moteur | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 169, 327 | porte LLM (voie Claude à prouver) |
| 119 | Appels LLM texte de Honcho (deriver, dialectic) via un alias LiteLLM | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 3, 169 | porte LLM (voie Claude à prouver) |
| 121 | Rappel garde_glm (callback LiteLLM) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 24, 169 | porte LLM (voie Claude à prouver) |
| 171 | claude-code-router | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 23, 24, 169 | porte LLM (voie Claude à prouver) |
| 133 | routeur_modeles.py (cran « libre » qwen) | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 24, 169 | porte LLM (voie Claude à prouver) |
| 306 | vLLM Semantic Router (routage des modèles par tâche) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 37, 169 | porte LLM (voie Claude à prouver) |
| 166 | Agent Router (ex Envoy AI Gateway) | RÉPOND | sonde SLO, canari | - | étape ou décision d'Ocyan |
| 167 | TensorZero | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | machine pas encore là ou pas choisie |
| 168 | Kong AI Gateway | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | machine pas encore là ou pas choisie |
| 170 | new-api | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | machine pas encore là ou pas choisie |
| 172 | Higress | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | étape ou décision d'Ocyan |
| 164 | Bifrost (passerelle LLM) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 24 | machine pas encore là ou pas choisie; porte LLM (voie Claude à prouver) |

### Étape 2b Langfuse (6 modules)

| # | module | niveau (15:25 ET) | ce qui manque | attend (amont pas EN SERVICE) | attend aussi |
|---|---|---|---|---|---|
| 35 | Évaluateurs Langfuse (6 en ligne) | RÉPOND | sonde SLO, canari | 37, 169 | porte LLM (voie Claude à prouver) |
| 259 | Juge LLM calibré dans Langfuse (porte de qualité) | RÉPOND | sonde SLO, canari | 24, 35, 169 | porte LLM (voie Claude à prouver) |
| 260 | Jeux de tests et expériences Langfuse (non-régression) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 24 | porte LLM (voie Claude à prouver) |
| 261 | DSPy + GEPA (amélioration automatique des consignes) | RÉPOND | sonde SLO, canari | 24, 169, 259, 260 | porte LLM (voie Claude à prouver) |
| 104 | Détection des appels répétés dans Langfuse | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | - | porte LLM (voie Claude à prouver) |
| 126 | Plugin Hermes langfuse | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1, 37 | porte LLM (voie Claude à prouver) |

### Étape 2c Garde de quota et GLM (6 modules)

| # | module | niveau (15:25 ET) | ce qui manque | attend (amont pas EN SERVICE) | attend aussi |
|---|---|---|---|---|---|
| 326 | onWatch (quotas en direct : GLM chez Z.ai) | INSTALLÉ | démarrage, sonde santé, sonde SLO | - | - |
| 24 | GLM glm-5-3-flash-uncensored, fournisseur ghost | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 169, 326 | porte LLM (voie Claude à prouver) |
| 25 | Bascule GLM (bascule_glm.py, bascule-glm.timer, passation) | RÉPOND | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 1, 24, 169 | porte LLM (voie Claude à prouver) |
| 149 | budget_glm.json + passation_quota.md | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 169, 326 | porte LLM (voie Claude à prouver) |
| 323 | Règle GLM = toujours flash (glm-5-3-flash-uncensored), sauf demande... | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 169 | porte LLM (voie Claude à prouver) |
| 142 | socle/SOCLE.md + skill doctrine-quota | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 1, 24, 169 | porte LLM (voie Claude à prouver) |

### Étape 2d Prefect et Nomad (l'eau) (14 modules)

| # | module | niveau (15:25 ET) | ce qui manque | attend (amont pas EN SERVICE) | attend aussi |
|---|---|---|---|---|---|
| 43 | Node pool Nomad « portable » + ConditionACPower / tâche Windows sur... | RÉPOND | sonde SLO, canari | 37, 42 | - |
| 116 | Nomad check + check_restart (sonde de vie qui teste la vraie répons... | RÉPOND | sonde SLO, canari | 37, 42 | - |
| 228 | Nomad Autoscaler (mise à l'échelle des apps + du cluster) | RÉPOND | sonde SLO, canari | 37, 42 | - |
| 272 | Nomad : reprise ailleurs + photo de l'état | RÉPOND | sonde SLO, canari | 37, 42 | - |
| 329 | Prefect, cache des tâches (un appel identique deux fois = squelette) | RÉPOND | sonde SLO, canari | - | - |
| 115 | Découverte de services native de Nomad (provider nomad, contrôles d... | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 37, 42 | - |
| 106 | Cache des tâches Prefect (cache_policy) + flows en DAG | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 271 | Transactions + résultats persistés Prefect | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 45 | Contrôle d'admission (admission.py, ouvriers.slice CPUQuota/MemoryH... | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | - | - |
| 47 | Déport vers la tour (routeur sémantique, Chromium, ffmpeg, Python l... | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 37 | - |
| 316 | Délestage (load shedding) + tranche systemd ouvriers.slice | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 317 | Mesure du processeur par unité (systemd-cgtop + compte « Consumed »... | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 37, 100 | - |
| 290 | Nomad : trois serveurs (tour, VPS, portable) | RÉPOND | sonde SLO, canari | 37 | machine pas encore là ou pas choisie |
| 302 | alimentation_portable (portables Ubuntu) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 37, 42 | machine pas encore là ou pas choisie |

### Étape 2e Maillage (2 modules)

| # | module | niveau (15:25 ET) | ce qui manque | attend (amont pas EN SERVICE) | attend aussi |
|---|---|---|---|---|---|
| 14 | Collection artis3n.tailscale 1.2.1 (rôle machine) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 37, 38, 100 | - |
| 39 | WireGuard | INSTALLÉ | démarrage, sonde santé, sonde SLO, canari | - | portable allumé avec sa session |

### Étape 2f Alertes et vérification (12 modules)

| # | module | niveau (15:25 ET) | ce qui manque | attend (amont pas EN SERVICE) | attend aussi |
|---|---|---|---|---|---|
| 29 | Netdata (parent ML + relais d'alarmes) | RÉPOND | sonde SLO, canari | - | - |
| 346 | healthchecks (veilleur externe : crie si Gatus, le relais ou ntfy s... | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 334 | Gatus, 2e vérification « a-t-il produit quelque chose ? » pour chaq... | RÉPOND | sonde SLO, canari | - | - |
| 54 | Registre CAPA + dérive (R-20261215-025146-6347, preuve_derive_capa.sh) | RÉPOND | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | - | - |
| 30 | adnanh/webhook (réconciliateur) | DÉMARRÉ | sonde santé, sonde SLO, canari | 100 | - |
| 32 | Event-Driven Ansible (ansible-rulebook) | DÉMARRÉ | sonde santé, sonde SLO, canari | 100 | - |
| 31 | StackStorm (st2-web) | DÉMARRÉ | sonde santé, sonde SLO, canari | - | - |
| 55 | Battements Gatus (dead man's switch) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 108 | Sondes fonctionnelles Gatus (conditions sur le corps de la réponse) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 100 | - |
| 352 | Netdata, journaux des 3 machines au même endroit | RÉPOND | sonde SLO | 29, 37 | portable allumé avec sa session |
| 353 | Netdata, état SMART des disques (portables du père compris) | RÉPOND | sonde SLO, canari | 29 | machine pas encore là ou pas choisie |
| 350 | healthchecks.io hébergé (surveille le VPS depuis l'extérieur) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 346 | étape ou décision d'Ocyan |

### Étape 2g Chaîne GitOps (23 modules)

| # | module | niveau (15:25 ET) | ce qui manque | attend (amont pas EN SERVICE) | attend aussi |
|---|---|---|---|---|---|
| 53 | Semgrep, pre-commit, GitHub Actions avec branche protégée | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO, canari | - | - |
| 158 | Conftest (règles OPA appliquées au dépôt) | INSTALLÉ | démarrage, sonde santé, sonde SLO, canari | 53 | - |
| 345 | ansible-lint (relecture de chaque rôle avant le test) | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO, canari | 53, 100 | - |
| 4 | adr-tools | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO, canari | 100 | - |
| 11 | Ansible + ansible-pull en mode vérifier | RÉPOND | sonde SLO | 37 | - |
| 18 | Minuteries gitops-horaire.timer + derive-check.timer | DÉMARRÉ | sonde santé, sonde SLO | - | - |
| 99 | unattended-upgrades | DÉMARRÉ | sonde santé, sonde SLO | - | - |
| 17 | etckeeper | INSTALLÉ | démarrage, sonde santé, sonde SLO | 100 | - |
| 9 | gitleaks | INSTALLÉ | démarrage, sonde santé, sonde SLO, canari | 100 | - |
| 13 | Dépôt privé empire-ia-gitops | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 37, 100 | - |
| 102 | Rôle modules_retires (arrêt et désactivation déclarés) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 100 | - |
| 303 | Réglages des appareils posés une seule fois, en stratégies (Ansible) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 37 | - |
| 354 | Réconciliation root (modèle ansible-pull, minuterie systemd de root) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | - | - |
| 344 | Molecule (test de chaque rôle sur une machine Ubuntu 24.04 neuve av... | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO, canari | 53 | - |
| 347 | lychee (chaque lien de téléchargement des rôles vérifié avant les m... | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO, canari | 53 | - |
| 12 | ansible-lint | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO, canari | 53, 100, 345 | - |
| 157 | Dates de revue des ADR | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 4 | - |
| 293 | Betterleaks (successeur de gitleaks pour le connecteur) | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO, canari | - | - |
| 10 | Git + .gitignore (séparation configuration / état) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 100 | - |
| 141 | SOUL.md règles 31 à 33 | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 100 | - |
| 101 | Collection community.general 12.6.8 (git_config) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1, 100 | porte LLM (voie Claude à prouver) |
| 140 | audit-doctrine | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 1, 100, 158 | porte LLM (voie Claude à prouver) |
| 15 | Collections ansible.windows 3.3.0 + community.windows 3.1.0 | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 37, 100 | portable allumé avec sa session |

### Étape 3 Chaîne des Reels (24 modules)

| # | module | niveau (15:25 ET) | ce qui manque | attend (amont pas EN SERVICE) | attend aussi |
|---|---|---|---|---|---|
| 50 | Playwright | INSTALLÉ | démarrage, sonde santé, sonde SLO | 7 | - |
| 178 | Instaloader | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO, canari | - | - |
| 180 | librosa | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 181 | auto-subtitle | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 187 | MediaPipe | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 173 | MoneyPrinterTurbo (« Montage MPT ») | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 278 | Scrapling (collecte web pour l'expertise) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 338 | changedetection.io (pages de nouveautés sans flux) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 37 | - |
| 336 | Horizon (veille IA en direct : collecte, note, doublons, résumé, MCP) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 1, 24, 169 | porte LLM (voie Claude à prouver) |
| 184 | GPT Researcher | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 24 | porte LLM (voie Claude à prouver) |
| 185 | browser-use | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 169 | porte LLM (voie Claude à prouver) |
| 186 | Guardrails AI | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1 | porte LLM (voie Claude à prouver) |
| 335 | Guardrails AI, validateur de sortie (remplace la GARDE r25 maison) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1 | porte LLM (voie Claude à prouver) |
| 337 | RSSHub (flux pour les sites qui n'en ont pas) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 336 | porte LLM (voie Claude à prouver) |
| 262 | Ootto-AI (copie des dépôts publics MIT) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 1, 100 | porte LLM (voie Claude à prouver) |
| 263 | rea-unlimited (version d'Ocyan de morluto/rea) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1 | porte LLM (voie Claude à prouver) |
| 281 | rea (original de rea-unlimited) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1 | porte LLM (voie Claude à prouver) |
| 175 | Postiz (version postiz-cheap) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | connexion ou jeton d'un compte d'Ocyan |
| 183 | analytix | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | - | connexion ou jeton d'un compte d'Ocyan |
| 349 | Lecture des ventes Amazon Associates (un identifiant de suivi par c... | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 50 | étape ou décision d'Ocyan |
| 176 | shopify-mcp | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1 | connexion ou jeton d'un compte d'Ocyan; porte LLM (voie Claude à prouver) |
| 177 | DSers MCP | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 1 | connexion ou jeton d'un compte d'Ocyan; porte LLM (voie Claude à prouver) |
| 179 | instagram-account-mcp | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1 | étape ou décision d'Ocyan; connexion ou jeton d'un compte d'Ocyan; porte LLM (voie Claude à prouver) |
| 229 | MCP Instagram (compte pro) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 1 | étape ou décision d'Ocyan; connexion ou jeton d'un compte d'Ocyan; porte LLM (voie Claude à prouver) |

### Étape 4a Pièces maison du registre (remplacées) (17 modules)

| # | module | niveau (15:25 ET) | ce qui manque | attend (amont pas EN SERVICE) | attend aussi |
|---|---|---|---|---|---|
| 48 | Registre des modules / catalogue de services (inventory/modules.yml... | RÉPOND | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 100 | - |
| 136 | pointer.sh / point_prod.sh (lots 1-10, 21-30) | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | - | - |
| 148 | verifier-live | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 6, 7 | - |
| 150 | suite-chemin-critique.service + chemin_critique.md | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | - | - |
| 151 | minuteurs battants (bascule-passation, branchements-sonde, canal-ap... | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | - | - |
| 139 | heartbeat-ame | RÉPOND | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 1 | porte LLM (voie Claude à prouver) |
| 145 | GARDE CoVe | RÉPOND | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 1, 131 | porte LLM (voie Claude à prouver) |
| 137 | coeur-veille | INSTALLÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 1 | porte LLM (voie Claude à prouver) |
| 132 | Crochets jev_pre_llm.py + jev_routes.py | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 1, 3 | porte LLM (voie Claude à prouver) |
| 134 | crochet_fond.py (STORM, GraphRAG, contradicteur) | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 1, 24, 169 | porte LLM (voie Claude à prouver) |
| 135 | contradicteur.py + banc_refus.py | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 24 | porte LLM (voie Claude à prouver) |
| 138 | gate_heartbeat.sh + filtre wakeAgent | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 1 | porte LLM (voie Claude à prouver) |
| 143 | strangler-executeur | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 1 | porte LLM (voie Claude à prouver) |
| 144 | cerveau_entite | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 1 | porte LLM (voie Claude à prouver) |
| 146 | claude-tache, claude-empire | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 1 | porte LLM (voie Claude à prouver) |
| 76 | 45 minuteries en pause depuis le 9/12 | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | - | étape ou décision d'Ocyan |
| 147 | bureau.ps1 | DÉCIDÉ | pièce maison : sort par son remplaçant (section 6.3), aucune mesure à construire | 37 | portable allumé avec sa session |

### Étape 4b Hermes, mémoire et agents (30 modules)

| # | module | niveau (15:25 ET) | ce qui manque | attend (amont pas EN SERVICE) | attend aussi |
|---|---|---|---|---|---|
| 2 | Mémoire native Hermes (MEMORY.md, USER.md, session_search) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1 | porte LLM (voie Claude à prouver) |
| 105 | Skills natives de Hermes (SKILL.md, revue tous les 10 tours) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1 | porte LLM (voie Claude à prouver) |
| 6 | Serveur MCP filesystem « Cloudfare MPC » (mcp-duet, fastmcp) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 7 | - |
| 5 | Claude Code + Remote Control (claude-rc.service, tmux, linger) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 251 | Générateur MCP depuis une API officielle | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | - | - |
| 325 | Règle : face à une erreur, réparer la cause, jamais supprimer pour... | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 1 | Hermes Agent | RÉPOND | sonde SLO | 24, 100, 169 | porte LLM (voie Claude à prouver) |
| 3 | Honcho | RÉPOND | sonde SLO, canari | 169, 195 | porte LLM (voie Claude à prouver) |
| 364 | Graphiti (mémoire temporelle des faits et des décisions, serveur MC... | DÉGRADÉ | réparer le SLO | 3, 24, 37, 124, 169, 195 | porte LLM (voie Claude à prouver) |
| 195 | Conteneur honcho-ollama (embeddings nomic-embed-text) | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO, canari | 3, 37, 124, 364 | porte LLM (voie Claude à prouver) |
| 131 | Plugin Hermes empire-garde-sortie (GARDE r25) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1 | porte LLM (voie Claude à prouver) |
| 44 | Hermes Agent API Server (hermes gateway, port 8642, /api/sessions)... | RÉPOND | sonde SLO, canari | 1, 7 | porte LLM (voie Claude à prouver) |
| 49 | WhatsApp (passerelle Hermes) | RÉPOND | sonde SLO, canari | 1 | porte LLM (voie Claude à prouver) |
| 188 | Hermes self-evolution | RÉPOND | sonde SLO | 1, 169 | porte LLM (voie Claude à prouver) |
| 258 | Agent Skills (standard ouvert), une compétence par rôle | RÉPOND | sonde SLO, canari | 1, 100 | porte LLM (voie Claude à prouver) |
| 295 | hermes sessions export (export officiel des sessions) | RÉPOND | sonde SLO, canari | 1 | porte LLM (voie Claude à prouver) |
| 341 | Hermes Desktop + Webapp (ta seule app : parler à Hermes, par écrit... | RÉPOND | sonde SLO, canari | 1 | porte LLM (voie Claude à prouver) |
| 125 | Plugin Hermes empire-glm | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1, 24, 169 | porte LLM (voie Claude à prouver) |
| 130 | Plugin Hermes empire-parler | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1 | porte LLM (voie Claude à prouver) |
| 182 | ProactiveAgent | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1, 169 | porte LLM (voie Claude à prouver) |
| 307 | Choix des compétences et outils par Hermes (natif) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1 | porte LLM (voie Claude à prouver) |
| 318 | CLI-Anything (une CLI et un MCP pour chaque logiciel qui n'en a pas... | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 1 | porte LLM (voie Claude à prouver) |
| 321 | gpt-researcher (recherche approfondie obligatoire avant tout verdic... | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 24, 169 | porte LLM (voie Claude à prouver) |
| 322 | verification-before-completion (compétence Superpowers) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1, 131 | porte LLM (voie Claude à prouver) |
| 324 | systematic-debugging (compétence Superpowers) : aucune correction s... | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1, 53 | porte LLM (voie Claude à prouver) |
| 7 | Cloudflare Tunnel + Access (Managed OAuth, One-time PIN, WAF) | DÉMARRÉ | sonde santé, sonde SLO, canari | 6 | connexion ou jeton d'un compte d'Ocyan |
| 78 | github/github-mcp-server (serveur MCP officiel de GitHub) + GitHub... | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | étape ou décision d'Ocyan |
| 36 | MCP Inspector --cli (test de contrat) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 6, 7 | connexion ou jeton d'un compte d'Ocyan |
| 241 | MCP GitHub (officiel GitHub) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 78 | étape ou décision d'Ocyan |
| 320 | icm-architect (compétence Hermes : carte du système + restructurer) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 1 | étape ou décision d'Ocyan; porte LLM (voie Claude à prouver) |

### Étape 4c Sécurité et sauvegardes (11 modules)

| # | module | niveau (15:25 ET) | ce qui manque | attend (amont pas EN SERVICE) | attend aussi |
|---|---|---|---|---|---|
| 327 | Falco (surveillance des fichiers et du système en temps réel) + fal... | RÉPOND | sonde SLO, canari | 37 | - |
| 270 | NATS JetStream, écriture disque à chaque message | RÉPOND | sonde SLO, canari | - | - |
| 330 | bpftune (réglage automatique du réseau et du noyau) | RÉPOND | sonde SLO, canari | - | - |
| 331 | atop + atopacctd (aucune charge inexpliquée) | RÉPOND | sonde SLO | - | - |
| 8 | Terraform + fournisseur Cloudflare | INSTALLÉ | démarrage, sonde santé, sonde SLO, canari | - | - |
| 276 | TruffleHog (détection des secrets sur tout le disque) | INSTALLÉ | démarrage, sonde santé, sonde SLO, canari | - | - |
| 277 | OpenBao (coffre des secrets) | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO, canari | 37 | - |
| 351 | CrowdSec (bloque les attaques, Falco les voit seulement) | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO, canari | - | - |
| 269 | Litestream (SQLite sans perte) | INSTALLÉ | démarrage, sonde santé, sonde SLO | 169 | porte LLM (voie Claude à prouver) |
| 267 | pgBackRest (Postgres sans perte) | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO | 3 | porte LLM (voie Claude à prouver) |
| 275 | Onyx (recherche dans tout ton savoir, branchée aux agents) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 37, 124 | connexion ou jeton d'un compte d'Ocyan |

### Étape 4d Appareils, écran et outils (19 modules)

| # | module | niveau (15:25 ET) | ce qui manque | attend (amont pas EN SERVICE) | attend aussi |
|---|---|---|---|---|---|
| 342 | Glance (écran d'état « Obsidian Glassmorphism » dans le panneau de... | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO | 37, 326 | - |
| 46 | aide, timer hebdomadaire plafonné (Nice 19, CPUQuota 10 %) | RÉPOND | sonde SLO | - | - |
| 333 | models.dev (table des prix des modèles, sans LiteLLM) | RÉPOND | sonde SLO | - | - |
| 365 | Mitogen (stratégie mitogen_linear d'ansible-pull, accélérateur du m... | DÉMARRÉ | sonde santé, sonde SLO | 100 | - |
| 22 | uv | INSTALLÉ | démarrage, sonde santé, sonde SLO | 37 | - |
| 109 | systemd Restart=on-failure (self-healing) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 114 | Trivy, inventaire des bibliothèques (SBOM) + failles connues | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO | - | - |
| 117 | systemd WatchdogSec (sd_notify) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 152 | CNCF Landscape | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 100 | - |
| 153 | OSS Insight | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 100 | - |
| 154 | OpenSSF Scorecard | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 53 | - |
| 174 | Voyager | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | - | - |
| 343 | Beszel (charge de chaque appareil en direct, pour l'écran d'état) | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO | 37, 342 | - |
| 75 | Open WebUI | RÉPOND | sonde SLO, canari | 24, 124, 169 | porte LLM (voie Claude à prouver) |
| 366 | Skills de Matt Pocock (mattpocock/skills : improve-codebase-archite... | DÉMARRÉ | sonde santé, sonde SLO, canari | 1 | porte LLM (voie Claude à prouver) |
| 120 | Embeddings de Honcho sur nomic-embed-text | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 3, 124, 195, 364 | porte LLM (voie Claude à prouver) |
| 319 | Windows-MCP (piloter le bureau Windows du portable) | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 37 | portable allumé avec sa session |
| 291 | NUT (Network UPS Tools) + onduleur | DÉCIDÉ | installation, démarrage, sonde santé, sonde SLO, canari | - | étape ou décision d'Ocyan |
| 339 | Claude Desktop avec l'utilisation de l'ordinateur (pilotage du port... | DÉCIDÉ | osquery, démarrage, sonde santé, sonde SLO, canari | 37, 319 | portable allumé avec sa session |
