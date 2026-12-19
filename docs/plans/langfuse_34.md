# Plan de mise en service : Langfuse (module 34 de docs/SLO_MODULES.json)

Écrit le 19/12/2026 (session Claude sur la tour, en mode poussé). Ce plan ne porte aucun niveau : le niveau se lit
seulement dans Prometheus (`empire:module:niveau{numero="34"}`, http://localhost:9095), avec l'heure de la mesure.

- Rôle `langfuse_tour`, tag `langfuse`. Poussée depuis la tour, jamais le playbook entier :
  `ansible-playbook -i inventory/hosts.yml site.yml --tags langfuse -e gitops_controleur=tour`
- Sans `-e gitops_controleur=tour`, l'hôte `tour` est joint en SSH par l'alias `tour`, qui n'existe que dans
  ~/.ssh/config du VPS : « Could not resolve hostname tour » (constat du 19/12 15:48 ET). host_vars/tour.yml ne met
  `ansible_connection: local` que si le contrôleur est la tour.
- Hors minuterie, les collections de requirements.yml ne sont pas installées sur la tour : `ansible-galaxy collection
  install -r requirements.yml` avant la poussée (sinon « couldn't resolve module/action 'ansible.windows.win_shell' »).

## Étapes et preuve de chaque niveau

| Niveau | Preuve lue par Prometheus (fiche, champ « preuve ») | Ce qui la fait tenir |
|---|---|---|
| 2 INSTALLÉ | `count(gatus_results_endpoint_success{name="langfuse-web"})` | sonde Gatus langfuse-web (VPS) |
| 3 DÉMARRÉ | `count(gatus_results_endpoint_success{name="langfuse-web"} == 1)` | conteneur langfuse-web lancé (compose officiel + surcouches du rôle) |
| 4 RÉPOND | même requête | web vivant, borne mémoire 1,5 Gio, tas de Node 1 Gio |
| 5t travail | objectif Sloth `langfuse-ingestions` (99 % des tâches ingestion et otel_ingestion terminées) | compteurs StatsD du worker par statsd_exporter (module 363) |
| 5c canari | `probe_success{job="canari-langfuse"}` sur 1 h et `increase(langfuse_queue_jobs_total{queue="otel_ingestion",type="completed"}[1h]) > 0` | trace OTLP canari toutes les 5 min (blackbox_exporter) |
| 5 | 5t et 5c verts toute la fenêtre de remontée (1 h) | rien à faire : ça tient, ou ça redescend |

## Erreurs connues (issues de langfuse/langfuse lues le 19/12) et correctif

| Erreur | Source | Correctif |
|---|---|---|
| Web (next-server) tué par le noyau chaque heure (CONSTRAINT_MEMCG, ~900 Mo) : niveau 34 à 1 de 11:13 à 11:23 ET le 19/12, dernier OOM 12:15 ET | doc Langfuse « Sizing & Scaling » et « Node.js memory settings » ; #9368 (aucun correctif mainteneur, NODE_OPTIONS proposé par le robot) | surcouche langfuse-memoire.yml : mem_limit = memswap_limit 1536m, `NODE_OPTIONS=--max-old-space-size=1024` (en place depuis 17:20Z, aucun OOM depuis) |
| ClickHouse sous-dimensionné : erreurs mémoire vues comme « Request Timed Out » | #19943 (fermée, PR #19944) : « le dimensionnement de ClickHouse est l'affaire de l'admin » | clickhouse-sobre.xml (fusions 4, caches réduits, mémoire 0,9 de la borne) |
| Tables système de ClickHouse qui grossissent sans fin | #13123 (fermée) | journaux système coupés, query_log et part_log gardés 3 jours |
| Worker : délais Redis répétés, reconnexion ioredis absente | #18572 (ouverte, PR #18597) | aucun à poser ; l'objectif Sloth langfuse-ingestions le verrait (failed_terminal) |
| Tâches d'ingestion en échec gardées dans Redis sans limite d'âge | #22198 (ouverte) | à surveiller : mémoire de redis (borne 200 Mo) |
| Worker : téléchargements S3 en ECONNRESET (sockets keep-alive périmés) en v3 | #18834 (fermée : passer en v4) | rester en v4 |
| Compteurs StatsD du worker mal documentés | #12645 (fermée, non prévue) | DD_DOGSTATSD vers statsd_exporter (surcouche langfuse-metriques.yml) |

## Hors module (non touché ici)

- Baisse d'un relevé à 14:55 ET le 19/12 : `up{job="gatus"}` à 0 pendant 30 s, toutes les fiches. Collecte de Gatus
  par le maillage : sessions maillage.
