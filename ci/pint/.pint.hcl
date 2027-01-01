# Config pint (cloudflare/pint) — barrière CI « anti-sélecteur PromQL mort ».
#
# Vérification reine : promql/series. Elle SIGNALE tout sélecteur qui ne matche AUCUNE série sur le serveur Prometheus
# nommé ci-dessous — exactement le bug « adresse périmée après découplage » (ex : probe_success instance 127.0.0.1:4200
# laissé dans une preuve après le déménagement de Prefect, le module resté coincé car sa preuve ne lisait plus rien).
#
# Deux usages, une seule config :
#   * CI GitHub (.github/workflows/pint.yml) — pint tourne HORS-LIGNE (pint --offline). Les coureurs GitHub n'atteignent
#     pas le tailnet (100.64.0.x), donc le bloc prometheus est ignoré ; restent les vérifications STATIQUES (syntaxe,
#     expressions régulières, agrégations fragiles, gabarits d'alerte, comparaisons manquantes…). C'est la barrière
#     active aujourd'hui sur chaque PR.
#   * Côté cluster — pint posé dans ~/.local/bin par roles/outils_utilisateur atteint Prometheus et joue EN PLUS
#     promql/series contre les vraies séries : c'est là que le sélecteur mort est effectivement attrapé. Le job en ligne
#     du workflow (vars.PINT_ONLINE) fera de même dès que le CI aura un accès au tailnet (voir l'issue).
#
# required = true : en ligne, si le serveur est injoignable pint ÉCHOUE plutôt que de laisser passer un faux vert
# silencieux. Hors-ligne (--offline), ce bloc est simplement ignoré, aucune requête n'est envoyée.
prometheus "empire" {
  uri      = "http://100.64.0.2:9095"
  timeout  = "45s"
  required = true
}

# Rien d'autre à régler : avec un serveur configuré, pint joue promql/series tout seul, et `pint lint` sort en erreur
# dès un problème de gravité Bug ou plus (un sélecteur mort EST un Bug). Les avertissements connus et voulus des règles
# verite (Watchdog `vector(1)`, SondeSansMesure) restent de simples avertissements : ils n'échouent pas la barrière.
