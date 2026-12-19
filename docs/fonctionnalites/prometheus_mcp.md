# Carte des fonctionnalités : serveur MCP du projet Prometheus

Règle [R-17] (Ocyan 18/12 21:37Z) : « Il suffit d'être assez proche des modules qu'on a déjà, puis de savoir exactement
toutes les fonctionnalités que les modules qu'on a déjà font vraiment. » Avant de chercher un nouveau module ou de
déclarer un trou, on cherche ici si un module qu'on a déjà fait le travail.

- Module : Prometheus MCP Server, dépôt prometheus/prometheus-mcp (ancien tjhop/prometheus-mcp-server), ligne du
  registre 585
- Version figée : v0.18.0 (nomad/jobs/prometheus-mcp.nomad.hcl, image ghcr.io/tjhop/prometheus-mcp-server figée par
  empreinte)
- Sources lues : README de v0.18.0 (outils, ressources, drapeaux, mesures) et de main (17/12/2026) ; code du tag v0.18.0
  (cmd/prometheus-mcp-server/main.go, pkg/mcp/registration.go, server.go, docs_updater.go) ; historique v0.18.0..main
- Lu le : 19/12/2026, par : session fait maison (Claude)

## Fonctionnalités

| fonctionnalité | ce qu'elle fait | réglage (fichier ou clé) | état | raison si OFF ou SANS OBJET | travail maison qu'elle peut remplacer |
|---|---|---|---|---|---|
| outils de base : query, range_query, series, label_names, label_values, metric_metadata | requêtes PromQL et lecture des séries | toujours chargés | ON | | scripts qui écrivent etat/*.txt pour que Hermes lise une mesure |
| outils docs_list, docs_read, docs_search | documentation officielle de Prometheus embarquée | toujours chargés | ON | | |
| mise à jour de la documentation | relit prometheus/docs toutes les 24 h (en mémoire) | --docs.auto-update | ON | | |
| list_alerts, list_rules | alertes actives, règles d'enregistrement et d'alerte (dont empire:module:niveau) | --mcp.tools | ON | | lecture des niveaux de la charte écrite dans des fichiers |
| list_targets, targets_metadata, alertmanagers | cibles, leur santé, Alertmanagers découverts | --mcp.tools | ON | | |
| build_info, runtime_info, flags, config, tsdb_stats, wal_replay_status, healthy, ready | état et réglage de Prometheus | --mcp.tools | ON | | |
| exemplar_query | exemplaires liés aux séries | --mcp.tools | ON | | |
| reload | relit la configuration et les règles de Prometheus | --mcp.tools | ON | | |
| quit | arrête Prometheus | absent de --mcp.tools | OFF | arrêterait le vérificateur de toute la charte sur un appel de modèle (décision de la session, à confirmer par Ocyan) | |
| snapshot, delete_series, clean_tombstones | API d'administration de la base | --dangerous.enable-tsdb-admin-tools absent | OFF | API d'administration de Prometheus fermée par Ocyan (18/12 18:13Z) | |
| list_stores | magasins de Thanos | --prometheus.backend=prometheus | SANS OBJET | pas de Thanos | |
| ressources prometheus:// (list_metrics, targets, tsdb_stats, docs) | mêmes lectures en ressources MCP | aucun | ON | | |
| transport HTTP (Streamable HTTP, /mcp) | un serveur pour plusieurs clients, par le maillage | --mcp.transport=http, --web.listen-address | ON | | |
| transport stdio | serveur lancé par le client | --mcp.transport | OFF | un seul serveur placé par Nomad ([F-27]) plutôt qu'un processus par session de Hermes sur le VPS (plafond 30 %) | |
| mesures du serveur (/metrics) | prom_mcp_server_ready, appels d'outils et d'API, durées | --web.telemetry-path | ON | | |
| sortie TOON | réponses en Token-Oriented Object Notation | --mcp.enable-toon-output | OFF | le projet ne garantit pas le gain (README) ; JSON reste la forme que les règles de Hermes savent lire ; à essayer avec une mesure de Langfuse | |
| journaux envoyés au client | notifications de journal vers Hermes | --mcp.enable-client-logging | OFF | ajoute du texte au contexte de chaque appel ; les journaux restent dans Nomad | |
| troncature des réponses | limite le nombre de lignes rendues | --prometheus.truncation-limit | OFF (0) | le modèle peut la poser par appel ; une limite globale couperait les règles de niveaux | |
| TLS et authentification du serveur | web.config.file de exporter-toolkit | --web.config.file | OFF | écoute sur le maillage Headscale seulement ; à poser si une autre machine que le VPS doit l'appeler | |
| socket systemd | activation par systemd | --web.systemd-socket | SANS OBJET | job Nomad | |

## Travaux maison que ce module peut reprendre

| pièce maison | fonctionnalité qui la remplace | preuve à obtenir |
|---|---|---|
| scripts qui écrivent etat/*.txt pour Hermes (écart 2, inventaire de docs/PIECES_MAISON.md) | outils query et list_rules lus par Hermes | objectif de Sloth prometheus-mcp-outils-reussis tenu, puis chaque fichier retiré avec le oui d'Ocyan |

## Ce que ce module ne fait pas

- Il n'écrit rien dans Prometheus (pas de règle, pas de série) : lecture et gestion seulement.
- En v0.18.0, il ne sert pas d'appel d'outil en une seule requête HTTP (session obligatoire) : pas de canari par sonde
  Gatus avant v0.19.0 (docs/erreurs_connues/prometheus_mcp.md, ligne 5).
