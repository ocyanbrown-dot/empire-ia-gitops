# Erreurs connues : rôle eau (prometheus/prometheus, prometheus-community/windows_exporter, node_exporter)

Base d'erreurs connues, [R-15]. Écrite le 19/12 avant que eau_mesure.py lise ses mesures dans Prometheus au lieu des
exportateurs ([F-26], « plus de contradiction svp »).

- Version figée : prometheus 3.17.0 (roles/verite/defaults/main.yml), windows_exporter 0.32.1
  (roles/portable_windows/defaults/main.yml), node_exporter (roles/node_exporter)
- Lu le : 19/12 22:15 ET, par : session GitOps (Claude)
- Sources lues : gh api search/issues sur prometheus-community/windows_exporter (« windows_memory_available_bytes »
  3, « memory metrics renamed » 1, « windows_cpu_time_total » 24, titres lus) et sur prometheus/prometheus
  (« subquery recording rule staleness » 1). Titres seulement : à confirmer avant la prochaine montée de version.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Prometheus injoignable depuis le VPS : toutes les machines lues illisibles | réseau, tour éteinte | toutes | oui : eau_mesure.py tourne sur le VPS | 3 | 3 | 1 | erreur écrite par machine (« Prometheus <adresse> : … »), sonde eau-ecart rouge, jamais un chiffre inventé | tests/test_regle_source_unique.py::test_eau_mesure_lit_prometheus | lecture du code |
| 2 | Le portable n'a aucune série dans Prometheus alors que windows_exporter répond au VPS | collecte de la tour sur 100.64.0.3:9182 en échec (cause lue dans etat/garde_derive.txt, cibles de Prometheus) | 19/12 | oui : constaté 19/12 21:27 ET | 4 | 5 | 4 | alerte MachineSansMesure ; eau.txt dit le portable illisible au lieu d'un chiffre que la charte n'a pas | tests/test_regle_source_unique.py | etat/garde_derive.txt |
| 3 | Noms des métriques de mémoire de windows_exporter différents selon la version (available_bytes, physical_free_bytes) | collecteur memory réécrit au fil des versions | 0.2x à 0.3x | oui : RAM du portable | 2 | 3 | 3 | requête « or » sur les deux noms | à écrire | #772 (titre) |
| 4 | CPU de windows_exporter au-dessus de 100 % après une remise à zéro du compteur | compteur RTC | anciennes versions | peu : rate() sur 5 min | 2 | 1 | 3 | aucun | à écrire | #1299 (titre) |
| 5 | Plus de métriques après une montée de windows_exporter de 0.25 à 0.29 | changement de collecteurs | 0.25 à 0.29 | non : 0.32.1 posée d'emblée | 3 | 1 | 3 | collecteurs listés dans windows_exporter_collecteurs | à écrire | #1813 (titre) |
| 6 | Le SLI de Sloth lit une série enregistrée : absente si la règle d'enregistrement n'est pas chargée | règles verite et Sloth dans deux fichiers | toutes | oui | 3 | 2 | 3 | test promtool qui charge les deux fichiers (outils/tests_prometheus/sloth_eau.yml) | ci/verifs.sh promtool | lecture du code |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 19/12 | eau.txt disait le portable à 7.1 % pendant que Prometheus n'avait aucune mesure de lui | deux sources pour la même mesure | eau_mesure.py lit Prometheus ; test source_unique |
