### Intégration : LVM cache (dm-cache) au registre, n° 367

- Ocyan 19/12 00:36 ET « Oui, ajoute-le » : SSD de la tour (116 Go) en cache du disque dur de 1,8 To, mode writethrough.
- Ordre : données froides sorties du SSD d abord, puis lecture du disque dur (lsblk, pvs, lvs) ; un reformatage ou un
  redémarrage s arrête et demande son oui avant. Fiche dans docs/SLO_MODULES.json (preuve : part des lectures servies par
  le cache, dans Prometheus).
