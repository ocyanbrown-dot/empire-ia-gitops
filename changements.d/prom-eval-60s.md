## 31/12 5:48 PM ET : évaluation Prometheus à 60 s — moitié du CPU des règles rendue à la tour (FOCUS point 3)

Refs #836, #723, registre 357. La tour restait tendue (#723 : gatus-fonctions, prometheus-mcp et registre-images
évincés en boucle) parce que `verite-prometheus` brûlait 1 000 à 2 600 MHz réels pour 300 réservés (#836,
alerte `TacheNomadAuBoutDeSaPart`, silencée faute de place pour relever la réserve sans ressaturer la tour). La
cause racine mesurée : `sum(rate(prometheus_rule_evaluation_duration_seconds_sum[10m]))` = 0,47 cœur·s/s, soit
l'essentiel de l'appétit de Prometheus ; les trois groupes les plus lourds sont `niveaux` (0,086), les
SLI Sloth `nomad-placement` (0,064) et `gatus-mesure` (0,039). La cardinalité (~116 k séries) n'est pas en cause.

Les ~150 groupes de règles s'évaluaient tous toutes les 30 s (hérité du global), alors que chaque SLI de Sloth est
une sous-requête à pas de 1 min — `avg_over_time((…)[5m:1m])`, `[30m:1m]`, `[2m:1m]`. Évaluer un `[5m:1m]` deux fois
par minute recalcule le même résultat à 1 min près : du gaspillage pur. Porter `evaluation_interval` à 60 s aligne la
cadence sur le pas réel des SLI et divise par deux le CPU des règles (~0,47 → ~0,24 cœur, ~750 MHz rendus), sans
toucher une seule formule, fenêtre, objectif ni barrière — aucune SLI n'est affaiblie (règle de fond : jamais rétrécir
un SLI pour gonfler un niveau).

Innocuité vérifiée avant de toucher le cœur de mesure :
- La collecte (`scrape_interval`) reste à 30 s : la résolution des données brutes (node, cadvisor, `up`) ne change pas.
- Les fenêtres de SLI n'utilisent que `[5m]`, `[30m]`, `[2m]`, toujours avec le pas `:1m` : indépendantes de la
  cadence d'évaluation.
- Le `for:` le plus court parmi toutes les règles vivantes est 2 min (puis 3, 5, 10 min…) : ≥ 2 cycles à 60 s, la
  latence de détection reste de l'ordre de la minute. Le palier de niveau 5 dure 1 h : 60 pas au lieu de 120, même
  résultat.
- Aucune politique ni test ne fige 30 s : le seul `evaluation_interval: 30s` restant est la ligne de temps locale du
  test promtool `outils/tests_prometheus/niveaux.yml`, qui charge les règles (inchangées), pas cette config ; elle
  n'est pas touchée.

Changement : `roles/verite/templates/prometheus.yml.j2`, `evaluation_interval: 30s` → `60s` (une ligne, commentée),
rechargée à chaud par Prometheus sans redémarrage ni perte. Témoin après réconciliation :
`prometheus_rule_group_interval_seconds` = 60 et le taux de `rate(prometheus_rule_evaluation_duration_seconds_sum)`
divisé par deux.
