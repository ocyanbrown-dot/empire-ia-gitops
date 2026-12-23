## 23/12 02:35Z : canari MCP jusqu'à 512 Mo, AucuneAvanceeDepuis1h avec les alertes GitOps (FOCUS point 4)

Le canari prometheus-mcp-canari était tué faute de mémoire à 256 Mo à chaque exécution : memory_max = 512, réserve
inchangée. AucuneAvanceeDepuis1h, en feu parce qu'ansible-pull est arrêté ([D-29]), rejoint le groupe des alertes GitOps
vers Hermes. Pas encore posé : ansible-pull étant arrêté, il faut une poussée manuelle (job Nomad et rôle verite). Test :
tests/test_alertes_gitops_avancee.py. Refs #730.
