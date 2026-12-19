## 19/12 06:20Z : squelette, lot 8, une alerte NOUVELLE réveille Hermes, plus un battement toutes les 30 min (FOCUS point 2)
- Mesuré (etat/squelette.txt 19/12 00:27 ET) : les gros groupes répétés sont finis (porte 4 533 appels le 17/12, 631 le
  18/12, 3 le 19/12) ; le répété encore vivant est heartbeat-ame (pièce maison #213) : sonde maison toutes les 30 min,
  et un passage du modèle à chaque changement, qui finit presque toujours en « diagnostic seulement, R-04 ».
- Remplaçant, modules officiels seulement, aucun processus ajouté :
  - Prometheus (rôle verite) : alerte SondeGatusRouge (gatus_results_endpoint_success == 0 depuis 10 min), essai promtool.
  - Alertmanager : SondeGatusRouge vers Hermes seul (Gatus prévient déjà Ocyan), toute autre alerte sauf Watchdog vers
    Hermes ET ntfy ; une alerte qui dure ne relance Hermes qu'une fois par 24 h, une alerte qui se tait jamais
    (send_resolved false). Sans secret posé : SondeGatusRouge ne part nulle part, rien ne change pour ntfy.
  - Hermes : plateforme webhook, route « alertes » (signature gitlab, filtre status firing, regroupement par groupKey,
    réponse au journal), sur l'adresse du maillage du VPS seulement ; secret généré une fois, dans ~/.hermes/.env.
- heartbeat-ame reste en marche ; il sera mis en pause au lot suivant, une fois une alerte réellement traitée par la route.

## 19/12 06:35Z : squelette, lot 8b, un seul réveil de Hermes pour toutes les alertes en feu (FOCUS point 2)
- Mesuré dans ~/.hermes/logs/gateway.log : la route « alertes » écoute depuis 06:23:49Z (100.64.0.1:8644, sans
  redémarrage) et Alertmanager l'a atteinte à 06:27:18Z, jeton accepté ; mais 11 groupes d'alertes ont donné
  11 passages du modèle en même temps (un groupe par alerte et machine).
- Alertmanager : la route Hermes des autres alertes regroupe par « verificateur » (étiquette externe de Prometheus,
  la même sur chaque alerte) : un seul réveil pour l'ensemble, au plus toutes les 15 min quand une alerte s'ajoute.

## 19/12 06:45Z : squelette, lot 9, heartbeat-ame et approfondissement en pause, remplacés par la route « alertes » (FOCUS point 2)
- Mesuré : la route webhook « alertes » de Hermes a traité de vraies alertes (heartbeat.jsonl 06:31Z et 06:32Z,
  « source » : « alertes » : SloBudgetEauVpsSous30, GitopsCommitTropLent, causes prouvées).
- production_flux_pauses : heartbeat-ame (#213) et approfondissement (#214) ajoutés (hermes cron pause, réversible) ;
  la source monitor maison d'approfondissement n'est plus branchée. Leur sonde Gatus « battements » passera au rouge,
  comme strangler-executeur au lot 5 (sondes orphelines : #153).
- Pannes connues [R-15] : docs/erreurs_connues/production_flux.md (nouveau).

## 19/12 07:10Z : squelette, lot 10, pièces maison gate_heartbeat.sh et approfondissement_sujet.sh retirées (FOCUS point 5)
- Oui d'Ocyan 19/12 07:04Z : « tu peux retirer Gate Heartbeat et tu peux retirer Approfondissement Sujet. En autant
  qu'on a leur remplaçant ». Remplaçant prouvé : route webhook « alertes » de Hermes (analyses 06:31Z et 06:32Z dans
  heartbeat.jsonl), 0 tâche cron de Hermes avec modèle depuis 06:47Z.
- Retirés du dépôt (Git les garde) : les 2 scripts, leurs essais (essai_gate_heartbeat.sh, essai_approfondissement_sujet.sh,
  tests/test_eau_reveil_heartbeat.py), leurs lignes de ci/verifs.sh et de ci/regles/pieces_depot.txt, les tâches qui
  branchaient la source monitor d'approfondissement. Copies du VPS retirées par le rôle (state: absent).
- Les tâches cron heartbeat-ame et approfondissement restent en pause (rien de supprimé dans jobs.json).

## 19/12 07:45Z : squelette, lot 11, Langfuse lu par son API v4, la porte du jour par appelant (FOCUS point 2)
- Cause lue (Ocyan 07:14Z « pourquoi le Langfuse voit aucun appel ? ») : le Langfuse de la tour est en v4 (file
  v4_legacy_api_usage, 172 ingestions OTel par heure dans etat/diag_langfuse_tour.txt). En v4 (events_only), l'ancienne
  GET /api/public/observations répond 404 et l'ancienne table ClickHouse « observations » n'est plus écrite. La preuve
  du proxy (« Langfuse illisible (HTTPError) »), squelette.py et appels_repetes.py lisaient ces deux voies : 0 toujours.
- Les trois lisent maintenant l'API officielle Observations v2 (/api/public/v2/observations, pagination meta.cursor) ;
  la preuve écrit le code HTTP quand Langfuse refuse. squelette.txt ajoute la porte du jour par appelant.
- Cache : Redis exact du proxy, 41 lectures servies sur 433 depuis son démarrage (passage_oblige.txt 07:00 UTC) ;
  le cache Prefect INPUTS est à 0 parce qu'aucune tâche « muscle » n'a tourné en 7 jours.

## 19/12 08:20Z : squelette, lot 12, les 4 gagnants au registre et le cache exact pour les longs échanges (FOCUS point 2)
- Ocyan 19/12 07:35Z (« Ben oui, on les ajoute au registre. Je dis oui à tout ») : cache par le sens de LiteLLM avec
  RedisVL (lignes 52 et 286), BERTopic (ligne 584, nouvelle), DSPy avec GEPA (261 et 288), DeepEval (531) décidés,
  chacun avec sa fiche complète, sa comparaison au marché ([R-25]) et sa carte des fonctionnalités ([R-17]).
- Cause lue dans le code de LiteLLM v1.114.0 : aucune requête de plus de 4 messages n'est regardée ni rangée en cache
  (cache_params.max_messages, défaut 4), d'où 41 lectures servies sur 439. max_messages: null pour le cache exact.

## 19/12 08:30Z : squelette, lot 13, preuve que le plugin Langfuse de Hermes écrit (fiche 126, FOCUS point 2)
- Lu sur le VPS : Hermes appelle Claude par son abonnement direct (claude-subscription-directsdk), hors du proxy
  LiteLLM ; seul le plugin Langfuse officiel (installé et activé) peut tracer ses tours. Allumé n'est pas EN SERVICE.
- La preuve du passage compte les générations du plugin dans l'heure (métadonnée service = hermes-agent) avec l'heure
  de la dernière, et pousse la sonde Gatus traces-hermes-langfuse : rouge si Hermes a ouvert une session sans trace.
- squelette.txt dit qui remplit Langfuse (par nom) et ses plus gros groupes répétés ; une coupure de la lecture
  (RemoteDisconnected, 02:34 ET) est réessayée une fois, puis la cause dit la page.

## 19/12 : squelette, lot 14, BERTopic regroupe les appels répétés par le sens, sans LLM (registre 584, FOCUS point 2)
- Ocyan 19/12 07:35Z (« Ben oui, on les ajoute au registre. Je dis oui à tout ») et 07:14Z (« il va vraiment falloir que
  le squelette s'étende partout ») : le flux Prefect bertopic-groupes (roles/prefect_worker/files/bertopic_groupes.py)
  lit les générations Langfuse des 7 derniers jours (API officielle Observations v2, comme appels_repetes.py), garde le
  dernier message de l'utilisateur de chaque appel, calcule ses vecteurs avec nomic-embed-text (Ollama honcho-ollama de
  la tour, /api/embed, préfixe « clustering: ») et les regroupe avec BERTopic 0.17.4 (PCA et HDBSCAN de scikit-learn,
  mots par c-TF-IDF). Aucune représentation par LLM : zéro appel de modèle (règle d'Ocyan 17/12 13:20).
- Sortie : etat/groupes_bertopic.json et .txt de la machine qui exécute, artefact Prefect « groupes-bertopic »,
  battement Gatus bertopic-groupes (groupe squelette, 70 min, templates/61-bertopic.yaml.j2 posé par le VPS).
- Déploiement sans machine imposée ([R-18]) : file nomad du pool eau, code tiré de la branche valide, toutes les heures,
  une exécution à la fois, étiquette reprise, regroupement persisté (stockage partagé de fuites_depot.py).
- Installation : « uv tool install prefect --with paramiko --with bertopic==0.17.4 --excludes » (même mécanisme que
  paramiko), sauf sur le VPS. Dans la roue officielle 0.17.4, sentence-transformers est une dépendance dure (METADATA lu) :
  elle est écartée avec hdbscan, umap-learn et llvmlite par l'option officielle de uv ; BERTopic tourne alors en
  installation légère (essai local de bout en bout avec BERTopic réel).
- Secrets : clés du projet Langfuse et jeton Gatus rangés par le passage du VPS dans la variable Nomad
  nomad/jobs/prefect-worker/linux/prefect, rendus au worker du groupe linux dans son environnement, jamais dans Git.
- Pièce de colle ajoutée à ci/regles/pieces_depot.txt : aucun module officiel ne relie Langfuse, Ollama, BERTopic,
  Prefect et Gatus ; le script ne fait que les appeler. Il remplace le repérage maison des familles d'appels
  (distiller_appels*, docs/PIECES_MAISON.md).
- Limite écrite (docs/erreurs_connues/prefect_worker.md, ligne 28) : Langfuse, Gatus et honcho-ollama ne sont joignables
  que sur la tour ; une exécution prise par le portable le dit en clair (cause qui nomme la machine et l'adresse).
  Aucun port ouvert. Décision à prendre par Ocyan : ouvrir Langfuse et Gatus au maillage, ou écrire une raison
  matérielle pour la file de la tour.

## 19/12 : squelette, lot 14 suite, BERTopic lit Langfuse, Ollama et Gatus par le maillage privé (FOCUS point 2)
- Décision de la coordination du 19/12 08:53Z, prise pour Ocyan : maillage privé seulement, jamais public. La limite de
  la ligne 28 (docs/erreurs_connues/prefect_worker.md) est levée : le flux bertopic-groupes peut tourner sur tout worker
  Linux de la file nomad (tour, portable WSL2).
- Mécanisme officiel déjà en service pour Gatus, Prefect et Backstage : tailscale serve --tcp (rôle maillage_serve),
  qui relaie le port de l'adresse 100.64 de la machine vers 127.0.0.1 sans changer l'écoute du service ni ouvrir un
  port sur l'IP publique ou le réseau local. Aucune publication Docker sur une adresse du maillage (elle échouerait au
  démarrage tant que tailscale0 n'est pas monté).
  - Langfuse web : l'entrée langfuse du rôle visait 3000, où rien de Langfuse n'écoute ; corrigée en 3100 (port mesuré
    le 17/12 20:47Z, le même que le tunnel langfuse-vers-vps). 100.64.0.2:3100.
  - Ollama de honcho-ollama : nouvelle entrée ollama-vecteurs, 100.64.0.2:11434 vers 127.0.0.1:11434 de la tour. Son
    compose est celui de Honcho, hors du dépôt : si le port n'y est pas publié sur l'hôte, le flux le dit en clair.
  - Gatus du VPS : déjà relayé en 100.64.0.1:8090.
  - Pare-feu : aucun rôle n'en gère sur le VPS ni la tour (ufw seulement sur le portable, pour SSH) ; la restriction au
    maillage vient de l'adresse d'écoute de tailscale serve.
- Flux : adresses du maillage par défaut, données au worker par les variables du déploiement (EMPIRE_LANGFUSE_URL,
  EMPIRE_GATUS_URL, EMPIRE_OLLAMA_URL), tirées de maillage_ip (host_vars) par le rôle prefect_worker. Plus de lecture du
  Docker local pour Ollama. Un service muet donne une cause qui nomme la machine, l'adresse et le relais.
- Tests rouges puis verts : tests/test_bertopic_groupes.py (4 nouveaux). Pannes connues : maillage_serve lignes 7 à 10,
  prefect_worker ligne 32.

## 19/12 10:00Z : squelette, lot 15, Hermes par le proxy LiteLLM (FOCUS point 2)
- Relevé du 19/12 09:30 UTC : 69 appels de Hermes dans l'heure, 0 par le proxy (preuve rouge, vraie). Le plugin
  claude-subscription-directsdk de Hermes refuse ANTHROPIC_BASE_URL ; sa voie officielle est son réglage upstream_url
  (http:// permis vers une adresse de bouclage) avec l'en-tête du proxy dans ANTHROPIC_CUSTOM_HEADERS du .env de Hermes.
- Le rôle passage_litellm pose l'en-tête, puis l'adresse seulement si le proxy est prêt ET si la passerelle de Hermes
  qui tourne porte déjà l'en-tête (elle lit son .env au démarrage) ; retrait symétrique. Aucun redémarrage forcé.
- Décision d'Ocyan du 17/12 21:12 UTC : le proxy est la route obligée de chaque appel Claude (cache, traces).

## 19/12 : Hermes relancé en douceur pour passer par LiteLLM (FOCUS point 2)

- Relevé du 19/12 16:00 UTC (etat/passage_oblige.txt) : 25 appels de Hermes dans l'heure, 0 par le proxy ; upstream_url
  jamais posé, parce que la preuve du lot 15 (en-tête visible dans /proc) ne pouvait pas devenir vraie : Hermes charge son
  .env en Python.
- Nouvelle preuve : la passerelle qui tourne a démarré après la dernière écriture du .env. Sinon une seule relance en
  douceur par le rechargement officiel de l'unité (Hermes finit ses tours, puis systemd le relance), oui d'Ocyan du
  19/12 16:01 UTC ; route posée dans le même passage une fois la nouvelle passerelle active. Bilan : etat/hermes_route.txt.
