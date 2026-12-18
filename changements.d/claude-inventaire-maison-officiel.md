## Intégration : inventaire des pièces maison par Ansible (VPS, tour, portable)

Zéro maison ([F-17], Ocyan 18/12 18:54Z). Nouveau rôle `inventaire_maison`, play « Inventaire des pièces maison (VPS,
tour, portable) » : `ansible.builtin.find`, `ansible.windows.win_find`, `systemctl show`, `crontab -l`, les tâches de
Hermes et les tâches planifiées de Windows disent quelles pièces maison tournent encore ; un gabarit écrit
`etat/pieces_maison.md` sur le VPS (même format, lu par `suivi_pieces.py`). Remplace le script maison
`amorcage/pieces_maison.py` (VPS et tour seulement, 17/12) et couvre aussi le portable et les crochets de Hermes.
Lecture seule. Rejoué à chaque changement de docs/PIECES_MAISON.md (chaque lot qui retire une pièce).
