## 28/12 : Hermes (alertes), canari Langfuse gardé après le passage en job Nomad (FOCUS point 6)

Refs #706. La sonde canari-langfuse n'avait plus de mesure depuis le 24/12 18:12Z.

- roles/verite : joue la découverte de Langfuse lui-même quand le play ne lui a pas donné les clés.
- roles/langfuse_tour : le .env est lu dans langfuse_tour_dossier_cles quand aucun conteneur Compose ne tourne.
- roles/verite : adresse de secours sur 3100, le port du job Nomad.
- tests/test_canari_langfuse_apres_nomad.py : 3 échecs sur main, 4 verts ici.
