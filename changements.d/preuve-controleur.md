# Intégration : la preuve d'ansible-pull suit le contrôleur (issue #113)

Avant : les alertes et le SLO d'ansible-pull lisaient machine="vps", un clone arrêté depuis que la tour applique.

Après : ils lisent la machine qui a appliqué en dernier (tour, ou VPS en relais), testé par promtool.
