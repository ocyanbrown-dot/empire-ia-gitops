# Carte des fonctionnalités : Prometheus (avec Alertmanager, blackbox_exporter, node_exporter)

Règle [R-17] (Ocyan 18/12 21:37Z) : « Il suffit d'être assez proche des modules qu'on a déjà, puis de savoir exactement
toutes les fonctionnalités que les modules qu'on a déjà font vraiment. » Avant de chercher un nouveau module ou de
déclarer un trou, on cherche ici si un module qu'on a déjà fait le travail.

- Module : Prometheus, dépôt prometheus/prometheus, ligne du registre 357 ; avec Alertmanager (prometheus/alertmanager,
  ligne 358), blackbox_exporter (prometheus/blackbox_exporter, ligne 359), node_exporter (prometheus/node_exporter,
  lignes 332 et 71) et windows_exporter (prometheus-community/windows_exporter)
- Version figée : Prometheus 3.17.0, Alertmanager 0.35.1, blackbox_exporter 0.30.0 (roles/verite/defaults/main.yml ;
  promtool 3.17.0 aussi dans ci/verifs.sh) ; windows_exporter 0.32.1 (roles/portable_windows/defaults/main.yml) ;
  node_exporter NON figé (paquet Ubuntu prometheus-node-exporter, roles/node_exporter : version à vérifier sur chaque
  machine)
- Sources lues : prometheus.io/docs/prometheus/latest/feature_flags (page « latest », pas figée à 3.17.0),
  prometheus.io/docs/prometheus/3.5/configuration/recording_rules, prometheus.io/docs/alerting/latest/configuration,
  README de node_exporter et de blackbox_exporter (branche master), article sur les contrôles CEL de blackbox
  (apparus en 0.27.0). Ce qui n'a pas été relu pour la version exacte est marqué « à vérifier ».
- Lu le : 18/12/2026, par : sous-agent « cartes des fonctionnalités » (session Claude Duet)

État réel lu dans le dépôt : rôle verite sur la tour (prometheus.yml.j2, regles_verite.yml.j2, alertmanager.yml.j2,
blackbox.yml.j2, règles Sloth compilées depuis slo/*.yaml), node_exporter sur VPS et tour (textfile actif),
windows_exporter sur le portable, Gatus et l'exporteur de Prefect lus par Prometheus.

## Fonctionnalités

| fonctionnalité | ce qu'elle fait | réglage (fichier ou clé) | état | raison si OFF ou SANS OBJET | travail maison qu'elle peut remplacer |
|---|---|---|---|---|---|
| **Prometheus** | | | | | |
| Collecte (scrape) statique | lit les /metrics des cibles | `scrape_configs` / `static_configs` | ON | | |
| Histogrammes natifs à la collecte | histogrammes compacts | `scrape_native_histograms: true` | ON | | |
| Mesures de chaque collecte | durée, taille, échantillons par cible | `extra_scrape_metrics: true` (le drapeau du même nom est déprécié) | ON | | |
| Réétiquetage des cibles | réécrit cible, instance, paramètres de sonde | `relabel_configs` | ON | | |
| Réétiquetage des séries | renomme, garde ou jette des séries après collecte (ajouter `module=`) | `metric_relabel_configs` | À ACTIVER | | correspondance sonde -> module faite en Python dans compte_modules.py |
| Découverte par fichier | cibles lues dans un fichier JSON ou YAML relu seul | `file_sd_configs` | À ACTIVER | | listes de machines codées dans eau_mesure.py (conf eau.json) |
| Découverte par HTTP | cibles lues sur une adresse | `http_sd_configs` | à vérifier | | |
| Découverte par Nomad | cibles lues dans le catalogue Nomad | `nomad_sd_configs` | À ACTIVER (quand Nomad est EN SERVICE) | | |
| Fichiers de collecte séparés | une config de collecte par fichier | `scrape_config_files` | À ACTIVER | | |
| Limites de collecte | plafond d'échantillons, d'étiquettes, de taille | `sample_limit`, `label_limit`, `body_size_limit` | à vérifier | | |
| Règles d'enregistrement | calculent une série à chaque évaluation | `record:` (regles_verite.yml.j2) | ON (machine:cpu_occupe, machine:cpu_travail, machine:plafond_cpu, empire:slo_fichiers) | | calculs de eau_mesure.py et de compte_modules.py |
| Règles d'alerte | alerte quand une expression rend une série, avec `for` | `alert:` | ON (Watchdog, EauAuDessusDuPlafond, MachineMuette, CanariEnEchec, garde_derive) | | sondes poussées vers Gatus par les scripts |
| `keep_firing_for` | garde une alerte en feu après la fin de la condition | règle d'alerte | À ACTIVER | | |
| Options de groupe de règles | `interval`, `limit`, `query_offset`, `labels` du groupe | `groups:` | À ACTIVER | | |
| Évaluation concurrente des règles | groupes indépendants évalués en parallèle | `--enable-feature=concurrent-rule-eval` | ON | | |
| Métadonnées des règles d'enregistrement | type et unité déduits | `--enable-feature=auto-recording-metadata` | À ACTIVER | | |
| PromQL, tendance | `predict_linear`, `deriv` | expressions | ON (GitopsCommitVaGlisser, EauVpsVaDepasser30) | | |
| PromQL, absence et fraîcheur | `absent`, `absent_over_time`, `present_over_time`, `timestamp`, `time()` | expressions | ON en partie (`time() -` sur les séries gitops) | | contrôles « fichier frais » de preuves.sh.j2 quand la donnée est une série |
| PromQL, fenêtres | `max_over_time`, `min_over_time`, `increase`, `rate`, `changes`, `last_over_time`, `quantile_over_time` | expressions | ON en partie | | historiques eau_historique.jsonl et delais.txt |
| PromQL, histogrammes | `histogram_quantile`, fonctions natives | expressions | à vérifier (p50 et p95 des délais prévus par delais.py) | | |
| PromQL, jointures et étiquettes | `and`, `or`, `unless`, `on`, `group_left`, `label_replace`, `label_join` | expressions | ON (plafonds) | | logique de niveaux de compte_modules.py |
| Fonctions PromQL expérimentales | `info()`, `sort_by_label`, etc. | `--enable-feature=promql-experimental-functions` | OFF | expérimentales (verite_fonctions_eteintes, roles/verite/defaults/main.yml) | |
| Exemplaires | lien série vers trace | `--enable-feature=exemplar-storage` | ON | | |
| Instantané mémoire à l'arrêt | redémarrage plus rapide | `--enable-feature=memory-snapshot-on-shutdown` | ON | | |
| Autres drapeaux stables de la page | delayed-compaction, type-and-unit-labels, metadata-wal-records, created-timestamp-zero-ingestion, zstd-scrape, query-cost, etc. | `--enable-feature=` | à vérifier | liste lue sur « latest », pas sur 3.17.0 | |
| Rétention en durée | garde 30 jours | `--storage.tsdb.retention.time=30d` | ON | | |
| Rétention en taille | plafond disque | `--storage.tsdb.retention.size` | À ACTIVER | | |
| Échantillons hors ordre | accepte des points en retard | `storage.tsdb.out_of_order_time_window` | à vérifier | | |
| API HTTP de requête | /api/v1/query, query_range, series, labels | API | ON (lue par Gatus et compte_modules.py) | | |
| API d'administration | effacement de séries, instantanés | `--web.enable-admin-api` | OFF | Ocyan 18/12 18:13Z : écoute aussi sur le maillage sans authentification, permettrait d'effacer les données | |
| Cycle de vie | /-/reload, /-/quit | `--web.enable-lifecycle` | ON | | |
| Rechargement automatique de la config | relit la config toutes les 30 s | `--config.auto-reload`, `--config.auto-reload-interval=30s` (tel que posé, nom à vérifier sur 3.17.0) | ON | | |
| Récepteur remote write | accepte des écritures distantes | `--web.enable-remote-write-receiver` | ON | | |
| Récepteur OTLP | accepte des métriques OpenTelemetry | `--web.enable-otlp-receiver` | ON | | |
| Envoi remote write | copie les séries vers un autre stockage | `remote_write` | SANS OBJET | un seul Prometheus, pas de stockage long terme | |
| Fédération | un Prometheus lit un autre | /federate | SANS OBJET | un seul Prometheus | |
| Mode agent | collecte sans requête ni règle | `--agent` | OFF | contraire au rôle de vérificateur : n'évalue pas les règles (verite_fonctions_eteintes) | |
| Ancienne interface | interface 2.x | `--enable-feature=old-ui` | OFF | (verite_fonctions_eteintes) | |
| TLS et authentification du web | mot de passe et TLS sur l'interface et l'API | `--web.config.file` | À ACTIVER | | |
| Envoi vers Alertmanager | alertes poussées | `alerting.alertmanagers` | ON | | |
| Réétiquetage des alertes | modifie les alertes avant envoi | `alert_relabel_configs` | À ACTIVER | | |
| promtool check | vérifie config et règles | `promtool check config`, `check rules` (rôle verite, ci/verifs.sh) | ON | | |
| promtool test rules | tests unitaires des règles (série d'entrée, alerte attendue) | outils/tests_prometheus/*.yml, ci/verifs.sh | ON | | essais `--tester` des scripts de mesure |
| Remplissage des règles d'enregistrement | calcule le passé d'une nouvelle règle | `promtool tsdb create-blocks-from rules` | À ACTIVER | | |
| promtool query | requête en ligne de commande | `promtool query instant` | À ACTIVER | | `curl` + Python vers /api/v1/query |
| **Alertmanager** | | | | | |
| Arbre de routage | choisit le destinataire, regroupe | `route`, `routes`, `matchers`, `group_by`, `group_wait`, `group_interval`, `repeat_interval` | ON | | |
| `continue` et étiquettes de route | une alerte suit plusieurs routes | `continue` | À ACTIVER | | |
| Inhibitions | une alerte en tait d'autres | `inhibit_rules` | ON (MachineMuette) | | |
| Récepteur webhook vers ntfy | envoie l'alerte à ntfy, gabarit alertmanager de ntfy | `webhook_configs`, `?template=alertmanager`, `send_resolved` | ON | | envoi ntfy écrit en Python (compte_modules.py, eau_mesure.py) |
| Récepteur ntfy natif | | | SANS OBJET | n'existe pas dans la liste des récepteurs (doc de configuration) : on passe par webhook | |
| Autres récepteurs (courriel, Slack, Telegram, Discord, Teams, PagerDuty, Jira, etc.) | | `*_configs` | SANS OBJET | ntfy est le seul canal d'alerte | |
| Gabarits de message | texte des notifications | `templates` | À ACTIVER | | |
| Silences | taire une alerte pour un temps | API, interface, `amtool silence` | ON (natif, non utilisé) | | |
| Intervalles de temps | heures calmes ou actives | `time_intervals`, `mute_time_intervals`, `active_time_intervals` | OFF | Ocyan 18/12 18:13Z : alerte instantanée sur toute mort (16/12 20:36), aucune heure calme | |
| Grappe (cluster) | plusieurs Alertmanager | `--cluster.listen-address=` vide | OFF | Ocyan 18/12 18:13Z : un seul Alertmanager, la grappe n'a pas de pair et ouvrirait un port pour rien | |
| Mesures par récepteur et par alerte | métriques avec nom du récepteur, de l'alerte, du groupe | `--enable-feature=receiver-name-in-metrics,alert-names-in-metrics,group-key-in-metrics` | ON | | |
| Mémoire Go automatique | `--auto-gomemlimit` | ligne de commande | ON | | |
| amtool check-config | vérifie la config | rôle verite | ON | | |
| amtool config routes test | test de routage (quelle alerte va où) | `amtool config routes test` | À ACTIVER | | |
| Traçage, enregistreur d'événements | traces OpenTelemetry, journal d'événements | `tracing`, `event_recorder` | à vérifier | | |
| Watchdog (homme mort) | alerte toujours en feu, renvoyée toutes les 10 min | règle Watchdog + route repeat 10m | ON | | |
| **blackbox_exporter** | | | | | |
| Sonde HTTP | requête, codes attendus, en-têtes, corps, méthode, auth | module `http_2xx`, `ntfy_*`, `langfuse_canari` | ON | | |
| Contrôle du corps par regex | échoue si le corps correspond ou non | `fail_if_body_matches_regexp`, `fail_if_body_not_matches_regexp` | ON | | |
| Contrôle du corps JSON par CEL | expression sur le JSON de la réponse (depuis 0.27.0) | `fail_if_body_json_matches_cel`, `fail_if_body_json_not_matches_cel` | À ACTIVER | | lecture JSON en Python des API (Gatus, Prefect, GitHub) quand le test ne dépend pas de l'heure |
| Contrôle des en-têtes | échoue selon un en-tête | `fail_if_header_matches`, `fail_if_header_not_matches` | À ACTIVER | | |
| TLS et certificats | exige ou refuse TLS, date d'expiration du certificat | `fail_if_ssl`, `fail_if_not_ssl`, `probe_ssl_earliest_cert_expiry` | À ACTIVER | | |
| Date Last-Modified | date du document sondé | `probe_http_last_modified_timestamp_seconds` | à vérifier | | fraîcheur d'un fichier servi en HTTP |
| Sonde ICMP | ping | module `icmp` | ON (icmp_maillage) | | |
| Sonde TCP | ouverture de port, échange envoyer et attendre, STARTTLS | module `tcp_connect`, `query_response` | ON (diagnostic des routes, rôle verite) | | |
| Sondes DNS, gRPC, unix, websocket | | | OFF | Ocyan 18/12 18:13Z : aucune cible de ce type pour l'instant | |
| Débogage d'une sonde | `/probe?debug=true` | paramètre | ON (natif) | | |
| Rechargement de la config | SIGHUP, POST /-/reload, rechargement automatique | `--config.enable-auto-reload` | À ACTIVER | | |
| **node_exporter** | | | | | |
| Collecteurs par défaut | cpu, meminfo, loadavg, vmstat, diskstats, filesystem, netdev, pressure, stat, etc. | paquet Ubuntu | ON | | relevés `/proc/stat` et lecture brute de /metrics dans eau_mesure.py, eau_cause.py |
| Collecteur textfile | lit les fichiers *.prom d'un dossier | `--collector.textfile.directory` | ON (empire_gitops.prom) | | |
| Collecteur systemd | état de chaque unité, minuteries | `--collector.systemd`, `unit-include` | À ACTIVER | | `systemctl is-active` de preuves.sh.j2, niveau DÉMARRÉ de compte_modules.py |
| Collecteur processes | nombre de processus et fils par état | `--collector.processes` | À ACTIVER | | |
| Collecteur swap | espace d'échange par périphérique | `--collector.swap` | À ACTIVER | | |
| Collecteur cgroups | résumé des cgroups actifs | `--collector.cgroups` | À ACTIVER | | |
| Collecteurs interrupts, softirqs | détail des interruptions | `--collector.interrupts`, `--collector.softirqs` | À ACTIVER | | partie « interruptions » de eau_cause.py |
| Autres collecteurs désactivés par défaut | tcpstat, logind, ethtool, perf, buddyinfo, ksmd, sysctl, zoneinfo, network_route, etc. | `--collector.<nom>` | à vérifier | | |
| Collecteurs drm, wifi, drbd, infiniband | | | SANS OBJET | matériel absent (GPU NVIDIA lu par nvidia-smi, pas par drm) : à vérifier | |
| Filtre côté Prometheus | `collect[]`, `exclude[]` dans params | scrape config | à vérifier | | |
| **windows_exporter** | | | | | |
| Collecteurs cpu, memory, pagefile | CPU, mémoire, fichier d'échange du portable | MSI 0.32.1 | ON | | partie portable de eau_mesure.py |

## Travaux maison que ce module peut reprendre

| pièce maison | fonctionnalité qui la remplace | preuve à obtenir |
|---|---|---|
| roles/eau/files/eau_mesure.py | Remplacée. CPU travail : `machine:cpu_travail:pourcent` (déjà ON) ; part de l'hébergeur : règle sur `node_cpu_seconds_total{mode="steal"}` ; charge : `node_load1 / count(node_cpu_seconds_total{mode="idle"})` ; RAM et swap : `node_memory_*`, `rate(node_vmstat_pswpin[5m])`, pagefile Windows ; présence : `up{job=~"node\|windows"}` + `absent()` ; part de Prefect par file : `increase(prefect_flow_runs_terminal_total[1h])` par `work_queue_name` (étiquette de déploiement à vérifier dans l'exporteur) ; plafonds : EauAuDessusDuPlafond (ON) ; sondes eau-* : Gatus lit Prometheus (comme verite_sante_gatus) au lieu d'un pointeur poussé. Ne reste pas couvert : le fichier texte eau.txt (lecture par Backstage, l'interface ou l'API) et eau.json lu par flux_reel.py (placement, qui part à Nomad) | sondes eau-* vertes lues dans Prometheus, script arrêté |
| roles/eau_top/files/eau_cause.py | Partielle. Couvert : steal, interruptions, total machine (`node_cpu_seconds_total` par mode, collecteurs interrupts et softirqs). Non couvert : CPU par unité systemd et par scope (cgroups) : node_exporter n'expose pas le CPU par unité ; à chercher chez un module qu'on a (atop, déjà posé) puis prometheus-community/systemd_exporter (à vérifier) | |
| roles/atop/files/swap_cause.py | Partielle. Couvert : quand le swap s'est rempli (`min_over_time(node_memory_SwapFree_bytes[...])`, collecteur swap). Non couvert : qui tient le swap par processus (atop, déjà posé) et l'action swapoff puis swapon (Prometheus ne fait qu'observer ; Alertmanager ne fait qu'avertir) | |
| roles/gatus_preuves/files/releve_gatus_ntfy.sh | Retirée le 19/12 (relevé d'installation fait une fois, config dans le rôle gatus_preuves). Avant : inventaire de la config des conteneurs (image, montages, variables, réseaux) ; travail d'osquery (tables docker_*), pas de Prometheus | |
| roles/gatus_preuves/templates/preuves.sh.j2 | Partielle. Couvert : service actif (osqueryd, bpftune, aide) par le collecteur systemd (unités système) ; passage réussi d'aide par état de l'unité et dernière minuterie ; rouges de Gatus par `gatus_results_endpoint_success` puis alerte vers ntfy. Non couvert : fraîcheur d'un fichier quelconque (atop, models.dev, base onWatch), requête osquery réelle, âge du tableau Renovate et des PR (CEL n'a pas l'heure courante), lignes d'erreur du journal (module de journaux, pas Prometheus), texte des conditions en échec de Gatus (API de Gatus) | |
| roles/ansible_pull/files/delais.py | Partielle. Couvert : stockage, quantiles (`histogram_quantile`), fréquence (`increase`), alertes de glissement (déjà ON) ; état et heure du dernier passage par le collecteur systemd (unité ansible-pull). Non couvert : lire l'heure du commit et la note « valide » dans git ; il faut une source de ces horodatages (à chercher côté GitHub ou ansible-pull), delais.txt texte | |
| roles/ansible_pull/files/compte_modules.py (niveaux de la charte) | Oui, en règles d'enregistrement, avec une limite par niveau. 1 DÉCIDÉ : série statique `empire:module:decide{module}` écrite par le gabarit Ansible depuis docs/SLO_MODULES.json (configuration). 2 INSTALLÉ : série posée par Ansible dans le collecteur textfile au moment de l'installation (`empire:module:installe{module,version}`) ; la charte accepte « ansible / osquery » comme preuve ; osquery n'a pas d'exportateur Prometheus officiel connu (à vérifier). 3 DÉMARRÉ : `node_systemd_unit_state{state="active"}` (collecteur systemd, à activer) ; unités `systemctl --user` (Prefect, vérité) non couvertes par node_exporter d'après le README (à vérifier), conteneurs non couverts. 4 RÉPOND : `probe_success` ou `gatus_results_endpoint_success`. 5 EN SERVICE : fiche complète (série statique posée seulement si Conftest valide la fiche) `and` SLO tenu (`sloth_slo_info unless on(sloth_service) ALERTS{alertstate="firing"}` et erreur non NaN) `and` canari traité (`max_over_time(probe_success{...}[fenêtre]) == 1`, sauf cadencé). DÉGRADÉ : répond `and` alerte Sloth en feu. Niveau final : `(5 * c5) or (4 * c4) or (3 * c3) or (2 * c2) or (1 * c1)` sur l'étiquette `module` (le `or` garde le côté gauche). Comptes : `count(empire:module:niveau == 5)`. Baisse : alerte `empire:module:niveau < empire:module:niveau offset 10m` vers ntfy (charte). Ainsi Backstage n'a pas besoin d'un lecteur Prometheus dans Tech Insights : il affiche la série par son plugin Prometheus, Gatus la lit. Non couvert : vrai_compte.txt en texte, et la cause écrite en clair de chaque niveau (seulement des étiquettes) | `promtool test rules` qui rend les 6 niveaux sur des séries d'essai ; comparaison avec vrai_compte.txt sur une semaine avant l'arrêt du script |

## Ce que ce module ne fait pas

- Agir : swapoff, relance d'un service, réparation. Prometheus et Alertmanager observent et avertissent (récepteur
  webhook), ils n'exécutent rien (doc de configuration d'Alertmanager : récepteurs de notification seulement).
- Mesurer le CPU par unité systemd ou par processus : node_exporter donne la machine entière (README, collecteurs) ;
  vérifié le 19/12 (issue #19) : systemd_exporter ne collecte plus ce CPU depuis 0.6.0 (#105) ; le CPU par unité
  systemd vient de cAdvisor (oui d'Ocyan 19/12 06:14Z, PR #288), celui par processus de process-exporter.
- Lire osquery, le journal systemd, git ou une base SQLite : aucune de ces sources n'est un collecteur de
  node_exporter ; textfile n'accepte que des fichiers *.prom (README).
- Comparer une date du corps d'une réponse à l'heure actuelle dans blackbox : les contrôles CEL lisent le JSON sans
  heure courante (à vérifier sur 0.30.0).
- Écrire un rapport texte (eau.txt, vrai_compte.txt) : l'affichage passe par l'interface de Prometheus, Backstage ou
  l'API ; un fichier texte resterait du code.
- Placer le travail sur une machine : Nomad ([R-10]).
