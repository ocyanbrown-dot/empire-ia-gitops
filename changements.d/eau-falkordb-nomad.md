### eau : la base FalkorDB de Graphiti en job Nomad (issue à venir)

- FOCUS point 3 (l'eau : tout ce qui tourne est un job Nomad). Ocyan 20/12 00:23Z : « Quand je dis tout sur Nomad,
  c'est tout [...] Convertis [...] filecalldb [FalkorDB] [...] en job nomade ».
- Groupe falkordb du job graphiti : même image v4.24.1, même volume Docker graphiti_falkordb_donnees, même adresse
  127.0.0.1:16379. Le rôle graphiti_tour arrête l'ancien conteneur du compose, relance l'allocation, lit PONG, et
  seulement là retire le conteneur arrêté et le fichier compose ; le volume n'est jamais touché.
- ci/regles/hors_nomad_a_migrer.txt perd compose.yaml.j2 de Graphiti ; A_MIGRER_MAX 14 → 13.
- Preuve : tests/test_falkordb_nomad.py (rouge sur main, vert ici) ; docs/erreurs_connues/graphiti_tour.md lignes 3, 12, 13.
