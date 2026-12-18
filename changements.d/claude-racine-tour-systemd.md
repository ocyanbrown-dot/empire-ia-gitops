### Intégration : minuterie root de la tour lue par systemd et recopiée sur le VPS ([R-18])

- site.yml, premier play lancé par la tour : systemctl show des unités empire-gitops-racine (timer et service) sur la tour, recopié dans etat/racine_tour_systemd.txt. Le bilan root de la tour était absent de la tour même (lecture du 18/12 22:41Z).
- tests/test_racine_tour_visible.py : rouge d'abord, puis vert.
