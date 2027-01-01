### Veilleur d'unités : son canari n'écrit plus dans un dossier surveillé par Falco (FOCUS point 6)

- 01/01 : `falco-alerte-vps` est rouge environ 6 min sur 10 depuis l'arrivée de `veilleur-unites` (#1037, 08:15Z).
  Chaque passage écrivait l'unité jetable dans `~/.config/systemd/user`, que Falco surveille à raison.
- L'unité jetable va maintenant dans `$XDG_RUNTIME_DIR/systemd/user`, le dossier d'unités temporaires de systemd. Aucune
  règle Falco n'est changée : une écriture dans `~/.config/systemd` reste une alerte. Refs #152, #1035.
- Preuve : tests/test_veilleur_canari_hors_falco.py compare le dossier du canari aux chemins surveillés par Falco.
