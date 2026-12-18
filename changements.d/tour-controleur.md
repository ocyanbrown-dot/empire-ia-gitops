## Intégration : la tour peut devenir le contrôleur d'ansible-pull (interrupteur éteint)

- `gitops_controleur` (vps par défaut) choisit qui lance Ansible. Avec `tour`, la tour applique le dépôt au VPS par SSH sur le maillage et à elle-même ; la connexion de chaque hôte en découle (host_vars).
- Rôle ansible_pull_tour : clé SSH de la tour, posée dans authorized_keys du VPS avec `restrict,from="<ip maillage tour>"` seulement quand `ansible_pull_tour_controleur` est vrai (sinon retirée) ; clé d'hôte du VPS épinglée ; unité de la tour en mode contrôleur (rapide si commit nouveau, complet sinon).
- site.yml : premier et dernier plays « Contrôleur » mesurent le CPU du VPS par passage (cgroup de la session SSH) dans etat/passages_cpu.txt.
- Unités du VPS : repère de la tour de moins de 100 min (plus que la durée maximale d'un passage de la tour) = sortie 75 ; sinon le VPS reprend seul (relais).
- delais.py : étiquette de machine dans passages_cpu (GITOPS_MACHINE).
