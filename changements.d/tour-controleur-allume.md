## Intégration : la tour devient le contrôleur d'ansible-pull

- `ansible_pull_tour_controleur: true` (host_vars/tour.yml) : clé de la tour posée sur le VPS (restrict, from= IP maillage de la tour), unité de la tour en mode contrôleur ; le VPS passe en relais.
- Contrôleur : attente du verrou du VPS jusqu'à 1 h (passage du VPS en cours à la bascule).
- Unité de la tour : un passage arrêté sans résultat (ni 0 ni 2) relance un passage complet à la minute suivante.
