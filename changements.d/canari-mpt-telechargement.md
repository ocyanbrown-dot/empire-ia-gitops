### montage-mpt : le canari télécharge le bon chemin, et son script est reposé quand il change (FOCUS point 4)

- `mpt_canari.py` demandait `/download/tasks/<id>/final-1.mp4` : 404. L'API part déjà du dossier tasks : `<id>/final-1.mp4`
  répond 200 (1080x1920, son, 10,37 s). Le montage réussissait, la sonde restait rouge. Refs #342.
- `roles_a_jouer.py` : le script d'un canari rangé dans un rôle et posé par les tâches du play « Jobs Nomad » fait rejouer
  ces tâches quand il change. La PR #980 était fusionnée, mais l'ancien script tournait encore.
- Preuves : tests/test_mpt_canari.py et tests/test_script_canari_rejoue_taches.py, rouges avant, verts après.
