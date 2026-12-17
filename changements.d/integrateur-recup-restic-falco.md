## 17/12 : sauvegarde-restic, la place se mesure par restic ; falco-alerte-vps, exception pour l'agent invité QEMU (FOCUS point 6)
Focus point 5. Deux sondes rouges depuis le 17/12 vers 12:25 ET.
- sauvegarde_sauvegarde-restic (erreur place-vps-insuffisante, VPS 35 Go libres sur 96) : le rôle comptait la place de
  la première copie avec `du -scb`, taille brute, alors que restic déduplique, compresse (zstd) et saute les dossiers
  cache (--exclude-caches). Remplacé par la mesure de restic lui-même : `restic backup --dry-run --json` dans un dépôt
  d'essai vide local à la tour (rien n'est envoyé), mêmes exclusions ; `data_added_packed` = octets écrits. Bac à sable,
  restic 0.20.0 : `du` 28,7 Mo, mesure 5,04 Mo, dépôt réel 5,03 Mo. La mesure relit les sources : gardée 24 h
  (~/.cache/empire-restic-estimation.json), refaite si les sources ou exclusions changent. Marge inchangée (15 Go).
  Si la place manque encore, l'erreur Gatus porte les chiffres (place-vps-insuffisante-besoin-XGo-libre-YGo-marge-15Go).
  Sonde inchangée.
- garde_falco-alerte-vps : « Execution from /dev/shm » (règle officielle) déclenchée par sh < timeout < qemu-ga <
  systemd, l'agent invité QEMU de l'hébergeur. Exception par le point d'extension officiel (override condition append)
  limitée à cette chaîne exacte (noms et chemins /usr/bin/timeout, /usr/bin/qemu-ga, hôte seulement). Le même lancement
  reste tracé en NOTICE (sous le seuil WARNING de la sonde). Validé par `falco -V` (Falco 0.45.2, règles officielles) ;
  non testé en direct (pas d'eBPF dans le bac à sable).
