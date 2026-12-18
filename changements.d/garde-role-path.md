## Intégration : garde CI des chemins du contrôleur

Après le code 2 de la tour (PR 107) : la CI refuse une tâche command/shell qui lance un fichier de role_path sur l'hôte
visé, sauf delegate_to: localhost ou une condition sur gitops_controleur (ci/chemins_controleur.py). Le canari Mitogen
du rôle ansible_pull ne tourne plus que sur l'hôte qui lance lui-même ses passages.
