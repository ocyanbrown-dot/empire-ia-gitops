## Comparaison au marché de gitleaks, Semgrep, Trivy, Scorecard et Betterleaks (FOCUS point 6, issue #238)

Ocyan 19/12 16:32Z : « sont ils tous les meilleures de leur catégorie? ». Chaque fiche porte comparaison_marche
([R-25]) : au moins deux concurrents lus (dépôt, étoiles, dernière version) et la raison. Trivy, Scorecard et
Betterleaks restent les meilleurs de leur catégorie ; gitleaks reste choisi en attendant son successeur Betterleaks ;
Semgrep CE est à confirmer face à Opengrep, son fork libre ([R-19]), par un essai sur le dépôt.

## gitleaks prouvé par un canari lu dans Prometheus (FOCUS point 6, issue #238, issue #496)

gitleaks (9) tourne à chaque passage d'etat_runtime, mais sa fiche nommait une sonde jamais posée : il restait DÉCIDÉ.
Il peut aussi rendre 0 sans avoir rien relu (gitleaks/gitleaks #2129, #2281, #1464). À chaque battement, etat_runtime
rejoue maintenant le même chemin que le commit (« gitleaks git --staged ») sur un dépôt de test dont l'index contient un
faux jeton AWS tiré au hasard, et écrit le code retour et l'heure dans le collecteur textfile de node_exporter. La
fiche lit ces deux mesures. Test rouge puis vert : tests/test_gitleaks_canari.py.

## garde_derive lit pourquoi la collecte de cAdvisor échoue sur le VPS (FOCUS point 6, issue #238)

19/12 15:41Z : Prometheus ne collecte pas cAdvisor sur le VPS (« context deadline exceeded », aussi à 12:28Z) et
l'objectif cadvisor-mesure-des-services brûle depuis 12:09Z. Avant tout correctif, garde_derive lit par machine la durée
de collecte face au délai permis, la part réussie, le nombre de séries, le CPU de cAdvisor face à sa part Nomad, son
temps freiné par le noyau et le CPU pris par l'hébergeur. Panne connue 28 de verite.md. Test rouge puis vert :
tests/test_collecte_cadvisor.py.

## Sondes réelles, lot 4 : ansible-lint nomme la sonde de sa barrière déjà posée (FOCUS point 6, issue #238)

La fiche 12 (ansible-lint) nommait canari-ansible-lint, sonde jamais posée : le module restait DÉCIDÉ.
ansible-lint-barriere (Gatus sur l'API GitHub Actions, dernière passe du workflow Barrières sur main, posée au lot 1)
prouve qu'ansible-lint a tourné et réussi : la fiche la nomme pour installe, demarre et repond. Son canari reste à
poser. Les 5 autres barrières de la famille (gitleaks, Semgrep, Trivy, Scorecard, Betterleaks) ne tournent dans aucun
workflow : rien à sonder tant qu'elles ne sont pas installées. Test : tests/test_sondes_modules_lot2.py.

## Les 5 portes LLM écartées par Ocyan sortent du calcul (RETIRÉ) (FOCUS point 4, issue #238)

Décision 3 du plan, tranchée par Ocyan le 18/12 22:02Z ([F-23]) : Bifrost (164), Agent Router (166), Kong AI Gateway
(168), new-api (170) et Higress (172) sont écartés. Leurs fiches restaient « décidé » : Prometheus les comptait à DÉCIDÉ
et la règle 11 de la charte les poussait vers EN SERVICE. Chaque fiche porte maintenant le champ retire avec la phrase
datée d'Ocyan ; la charte les sort du calcul et de la poussée. TensorZero (167) attend toujours sa carte. Test rouge
puis vert : tests/test_portes_ecartees_retirees.py.

## Sondes réelles, lot 2 : Headscale nomme la sonde officielle déjà posée (FOCUS point 6, issue #238)

La fiche 37 (Headscale) nommait maillage-paires, sonde jamais posée : le module restait DÉCIDÉ. headscale-sante
(Gatus sur l'API officielle /health de Headscale, rôle gatus_preuves) le sonde déjà et était verte le 19/12 11:52Z ; la
fiche la nomme pour installe, demarre et repond (champ sonde_sante). Elle prouve RÉPOND au plus ; la preuve travail
reste à poser. Les autres sondes candidates ont été écartées : non posées par le dépôt, pièces maison, ou mesure pas
encore prouvée (cAdvisor INSTALLÉ). Test rouge puis vert : tests/test_sondes_modules_lot2.py.

## Alertmanager : ntfy borné à 4 alertes par message, objectifs sans NaN (FOCUS point 6, issue #238)

Deux causes vérifiées qui gardent Alertmanager (358) à RÉPOND : 28 refus de ntfy code 40041 (message trop long, lu dans
son journal le 19/12 10:46Z) et budgets « nan % » (0/0 dans une fenêtre de 5 min, moyenne de Sloth sur 30 j, slok/sloth
#231 et #657). max_alerts: 4 sur le récepteur ntfy ; « > 0 » sur chaque total compté par increase() ou rate() ; nom neuf
pour les 4 objectifs empoisonnés. Gardes de classe sli_sans_trafic et ntfy_message_borne (docs/CAPA.md). Test rouge puis
vert : tests/test_alertmanager_envois.py.

## garde_derive lit les erreurs d'envoi dans le journal d'Alertmanager (FOCUS point 6, issue #238)

19/12 10:17Z : la réserve de recherche GitHub est tombée à 0 en 6 h (cause vérifiée des 127 erreurs vers issues-github,
aucune dans la dernière heure), et ntfy refuse encore 10 envois par heure (clientError) sans statut connu. Le rapport lit
maintenant la fin du journal d'Alertmanager dans l'API de Nomad et compte chaque erreur par récepteur, adresses masquées.
Test rouge puis vert : tests/test_pousse_en_service.py.

## garde_derive lit la réserve d'appels GitHub (FOCUS point 6, issue #238)

Pour vérifier la cause des 127 erreurs serveur vers issues-github (19/12 09:50Z) : alertmanager-to-github ne compte un
appel GitHub qu'en cas de succès ; le rapport dit maintenant sa réserve d'appels la plus basse en 6 h et les envois
ratés de la dernière heure. Test rouge puis vert : tests/test_pousse_en_service.py.

## INSTALLÉ demande une sonde verte dans le jour (FOCUS point 4, issue #238)

La preuve installe tirée des sondes Gatus (190 fiches) tenait dès que la série existait ; Gatus la crée dès que la
sonde est écrite, même sans module. Elle demande maintenant la sonde verte au moins une fois dans le jour
(max_over_time sur 1 j). Pas de faux INSTALLÉ (charte, règle 3). Test rouge puis vert : tests/test_pousse_en_service.py.

## garde_derive nomme le récepteur qui rate (FOCUS point 6, issue #238)

Alertmanager 0.35 nomme le récepteur receiver_name (option receiver-name-in-metrics, déjà allumée) et la raison
reason : la ligne « envois ratés » lisait receiver et écrivait « récepteur ? » pour 129 échecs webhook en 6 h (19/12
09:16Z). Elle dit maintenant le récepteur et la raison. Test rouge puis vert : tests/test_pousse_en_service.py.

## Lot 1 des sondes réelles des modules (FOCUS point 6, issue #238)

Le tri des 138 modules qui nommaient une sonde Gatus jamais posée : 8 peuvent être mesurés par une sonde officielle Gatus
sans code maison. Nouveau fichier 56-modules.yaml (rôle gatus_preuves) : honcho, tunnel-prefect-vps, wireguard-secours,
nomad-services, et canari-conftest, molecule-barriere, ansible-lint-barriere, barriere-lychee (dernière passe finie du
workflow Barrières sur main). Les 130 autres n'ont pas de surface réseau, ne sont pas déployés ou sont des pièces maison.
Test rouge puis vert : tests/test_sondes_modules_lot1.py.

## 19/12 09:00Z : session charte, garde_derive.txt dit ce qui retient chaque module (FOCUS point 4, point 6)

Règle 11 de la charte (Ocyan 19/12 06:14Z) : pousser un module jusqu'à EN SERVICE commence par lire ce qui le retient.
Lu à 08:49:31Z : Alertmanager (358) et Prometheus (357) restent à RÉPOND, sans que le rapport dise pourquoi.
- roles/verite : garde_derive.txt liste chaque preuve fausse par module (empire:preuve:ok == 0), le budget d'erreur
  restant de chaque objectif de Sloth, les envois ratés d'Alertmanager par récepteur sur 6 h et les appels à GitHub
  d'alertmanager-to-github par statut sur 6 h.
- Test : tests/test_pousse_en_service.py::test_garde_derive_dit_ce_qui_retient_chaque_module.

## 19/12 06:55Z : session charte, preuve nommée pour 186 modules décidés (FOCUS point 4, point 6)

Règle 11 de la charte (Ocyan 19/12 06:14Z) : un module sans preuve nommée commence par sa preuve.
- docs/SLO_MODULES.json : 186 des 191 modules décidés sans preuve ont la leur, écrite depuis les sondes Gatus que leur
  fiche nomme (verificateur, sonde_sante, sonde_slo, sonde_canari), jamais par ressemblance de nom (R9). INSTALLÉ = la
  sonde existe dans Gatus, DÉMARRÉ et RÉPOND = elle est verte ; EN SERVICE seulement par un objectif de Sloth (26
  jauge-quota, 47 eau, 334 gatus), les autres ont leur objectif « à poser » ; canari = sonde canari nommée.
- Restent sans preuve : 78, 151, 365, 366, 367 (aucune sonde nommée dans leur fiche).
- Module 582 : comparaison au marché écrite dans sa fiche et sa carte (Ocyan 07:04Z) ; pfnet-research reste le meilleur.
- ci/regles/regles.py, règle 10 : une requête osquery se repère à sa clé ou à son SQL, pas au mot dans un nom de sonde.
- Test : tests/test_pousse_en_service.py (rouge sur main : 191 sans preuve).

## 19/12 06:40Z : session charte, règle 11, EN SERVICE seul point d'arrêt, poussée automatique (FOCUS point 4, point 6)

Ocyan 19/12 06:14Z : « en service, c'est le seul moment où est-ce qu'on arrête de pousser un module vers l'étape
supérieure » ; « Il faut que ça se fasse automatiquement » (issue #238).
- docs/CHARTE_STATUTS.md : règle 11. Alerte ModuleSousEnService (niveau < 5 depuis 10 min, avec la session de la
  fiche) ; 1re route d'Alertmanager vers alertmanager-to-github (pfnet-research, v0.3.2, module 582), job Nomad
  verite-issues : une issue par module, fermée seule à EN SERVICE, rouverte s'il redescend.
- Jeton : variable Nomad nomad/jobs/verite-issues posée par coordination_github depuis le fichier d'Ocyan.
- Module 16 (ansible-pull) : preuve nommée, EN SERVICE par l'objectif Sloth ansible-pull-passage.
- Tests : tests/test_pousse_en_service.py, outils/tests_prometheus/niveaux.yml (ALERTS du module 20).

## 19/12 05:00Z : session charte, charte des statuts v2, niveaux calculés en direct par Prometheus (FOCUS point 4, point 6)

Ocyan 19/12 03:51Z : « les valeurs EN SERVICE ne doivent pas être écrite par personne… la mention doit changer en un
clin d'oeil » (issue #238, [R-24]).
- docs/CHARTE_STATUTS.md v2 : chaque niveau défini par sa preuve exacte avec un exemple qui le distingue du voisin ;
  ILLISIBLE et RETIRÉ ajoutés hors échelle ; les 10 règles du calcul.
- roles/verite/templates/regles_niveaux.yml.j2 : règles d'enregistrement de Prometheus (groupe niveaux, 30 s)
  générées depuis le nouveau champ « preuve » des fiches : empire:module:niveau, empire:module:illisible,
  empire:module:degrade, empire:modules:par_niveau, alerte ModuleDescend au même cycle.
- 21 fiches nomment leur preuve (les 20 modules notés EN SERVICE le 18/12 22:52, plus 290 et 42). Les autres restent
  DÉCIDÉ tant que leur fiche ne nomme pas sa preuve (règle 9 : plus de ressemblance de nom). Module 20 : sa sonde de
  santé était celle du worker du VPS.
- outils/tests_prometheus/niveaux.yml (promtool) : module 20 arrêté = INSTALLÉ, 290 avec un seul votant = DÉCIDÉ,
  mesure absente = ILLISIBLE, remontée après 1 h, descente et alerte au même cycle, DÉGRADÉ.
- etat/garde_derive.txt affiche les niveaux lus dans Prometheus avec l'heure et le coût du calcul.
- Barrière 1 rouge sur main (outils/tests_prometheus/sloth_prometheus.yml) : l'essai donnait au portable l'ancien nom
  windows_cpu_time_total alors que la règle lit windows_cpu_time_seconds_total depuis la PR 243 ; nom corrigé dans
  l'essai, la règle ne change pas.

## 19/12 05:15Z : session charte, règles des niveaux posées avant prometheus.yml (FOCUS point 4)

Le passage de la tour sur e2aa41c (PR 247) est sorti en code 2 à 04:59Z : promtool check config refusait prometheus.yml
parce que regles/niveaux.yml, qu'il charge, était posé après lui dans la même boucle (« does not point to an existing
file », reproduit avec promtool 3.17.0). Règles posées d'abord ; garde de classe fichiers_avant_validation (docs/CAPA.md).

## 19/12 05:25Z : session charte, lecture des niveaux en UTC et cause des preuves Gatus illisibles (FOCUS point 4)

Lecture de 05:13:57Z : 0 EN SERVICE, 10 RÉPOND, 202 DÉCIDÉ (191 sans preuve nommée). Les heures écrites « UTC » dans
garde_derive.txt étaient l'heure locale de la tour (strftime utc=true). Preuves Gatus de 34, 268 et 361 illisibles :
séries de Gatus reçues par Prometheus lues dans garde_derive.txt avant de toucher ces preuves. Module 42 : sans mesure de
Nomad, INSTALLÉ est illisible, plus 0.

## 19/12 05:45Z : session charte, preuves Gatus lues dans le dernier résultat de chaque sonde (FOCUS point 4)

Lecture de 05:35:40Z : Prometheus reçoit gatus_results_endpoint_success (127 séries) ; la sonde de Langfuse s'appelle
langfuse-web. Les preuves de vie Gatus (20, 34, 74, 98, 268, 360, 361) lisent ce dernier résultat au lieu d'un compteur
qui ne bouge pas en 10 min pour une sonde à battement (restic 26 h, garde kanban 2 h).
