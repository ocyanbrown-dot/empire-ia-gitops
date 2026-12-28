## 28/12 : Hermes (alertes), l'adresse des vecteurs de Graphiti n'a plus qu'une source (FOCUS point 4)

Refs #198. host_vars/tour.yml forçait 127.0.0.1:11434, où plus aucun Ollama ne répond sur la tour. Une pose du rôle
graphiti_tour aurait remis cette adresse et effacé la correction faite dans Nomad le 28/12 à 12:15Z.

- host_vars/tour.yml : la valeur forcée est retirée ; celle du rôle (100.64.0.4, portable1) s'applique, la même que dans Nomad.
- tests/test_graphiti_adresse_vecteurs.py : une seule source, jamais la tour.
- Ne règle pas la lenteur de portable1, suivie dans #198.
