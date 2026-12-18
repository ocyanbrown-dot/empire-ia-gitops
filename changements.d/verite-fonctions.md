# Intégration : toutes les fonctions de la chaîne vérité allumées

Ocyan 18/12 17:42Z : aucun module avec des fonctions qui dorment, sauf celles éteintes exprès avec une raison écrite.
Inventaire fait sur la doc officielle de chaque version figée, puis vérifié avec les binaires officiels (promtool,
amtool, `prometheus --help`, `alertmanager --help`, `sloth validate`, `sloth server`).

- Prometheus : évaluation concurrente des règles, instantané mémoire à l'arrêt, exemplaires, relecture automatique
  de la configuration (30 s), adresse externe, récepteurs remote write et OTLP, histogrammes natifs et mesures de collecte.
- Alertmanager : inhibition (une machine muette ne déclenche que MachineMuette), noms d'alerte, de récepteur et de
  groupe dans ses mesures, limite mémoire automatique, adresse externe.
- blackbox_exporter : sonde icmp du VPS par le maillage.
- Sloth : `sloth validate` avant chaque compilation, interface officielle `sloth server` (127.0.0.1:8082).
- Les configurations de Prometheus et d'Alertmanager passent par l'outil officiel avant d'être posées (validate) : une
  configuration refusée ne remplace jamais celle qui tourne.
- Éteintes avec raison : `verite_fonctions_eteintes` (API d'administration, grappe, heures calmes, sondes sans cible,
  alertes page/ticket de Sloth, impossibles au format OpenSLO).

Test rouge d'abord : `tests/test_verite_fonctions.py`.
