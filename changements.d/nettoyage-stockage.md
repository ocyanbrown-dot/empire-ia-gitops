### Intégration : nettoyage du stockage, réglages officiels des caches et inventaire en lecture seule (rien retiré)

- Ocyan 19/12 16:01Z : « Faire un gros clean up de tout les stockage de tout les appareils ça serait bien » ; sur le
  portable : « En autant que docker ne prennent pas toute la place de mon stockage de portable ».
- Nouveau rôle root nettoyage_stockage (VPS, tour, Ubuntu de WSL2 ; passage gitops_racine, avant la bascule du stockage
  de Docker de la tour). Réglages officiels seulement, qui bornent des caches purs : journald `SystemMaxUse` (1 Gio, 500
  Mio dans WSL2), apt `APT::Periodic::AutocleanInterval "7"` (validé par apt-config), Docker `builder.gc`
  (defaultKeepStorage 2 Go VPS, 5 Go tour et WSL2) et rotation des journaux json-file (10m x 3), daemon.json FUSIONNÉ
  (l'existant l'emporte, data-root de docker_data_root gardé), validé par `dockerd --validate`, ancienne version gardée.
  Docker n'est redémarré que s'il n'a aucun conteneur en marche ; sinon le réglage attend le prochain démarrage (dit
  dans l'inventaire). Aucun service ni minuterie ajouté : le travail récurrent est fait par journald, apt-daily et dockerd.
- Inventaire en lecture seule par machine (etat/nettoyage_vps.txt, etat/nettoyage_tour.txt,
  etat/nettoyage_portable_linux.txt, etat/nettoyage_portable.txt pour Windows) : taille, reproductible ou NON, et la
  commande officielle qui libérerait la place. Ce qui n'est pas un cache est la liste pour la décision d'Ocyan.
- Sparse VHD de WSL2 laissé éteint, exprès : Microsoft l'a désactivé (--allow-unsafe, microsoft/WSL#13075) et il
  corrompt le disque quand C: se remplit (#41837) ; .wslconfig pas touché (le changer arrête la VM).
- Pannes connues : docs/erreurs_connues/nettoyage_stockage.md (12 lignes), wsl.md ligne 16, eau_top.md ligne 6,
  portable_windows.md ligne 9. Molecule : lot « nettoyage » avec vérification de chaque réglage par son propre outil.
