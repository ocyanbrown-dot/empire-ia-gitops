# Intégration : CPU du VPS pris par chaque passage ansible-pull, mesuré

- Coordination 17/12 23:02Z (question d'Ocyan : l'installation doit-elle manger le CPU du VPS ?). delais.py lit la comptabilité cgroup de systemd de l'unité (CPUUsageNSec) à la fin de chaque passage : etat/passages_cpu.txt (une ligne par passage) et la jauge empire_gitops_passage_cpu_secondes. C'est la mesure de base pour comparer Mitogen et un contrôleur sur la tour.
