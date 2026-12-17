## Intégration : tableau Projects « Empire IA » créé par le github-mcp-server (coordinateur 17/12 20:12Z)
- À chaque passage, appel_mcp.py cherche le tableau « Empire IA » (projects_list), le crée s'il manque (projects_write create_project), puis y ajoute chaque issue ouverte (add_project_item, idempotent côté GitHub).
- Preuve : ligne « tableau Projects (projects_write) » dans etat/coordination.txt, avec le numéro du tableau et le nombre d'issues ajoutées, ou l'erreur exacte (par exemple une portée project absente du jeton).
