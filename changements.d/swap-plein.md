### Intégration : swap plein de la tour réglé à la source (zram-generator officiel, alerte jugée sur les pages relues, web de Langfuse borné avec Node réglé) (Refs #21)

- Ocyan 19/12 16:01Z, sur le swap plein : « tu vas réglé ça ». Constat lu (etat/swap_tour.txt, 19/12 11:00 ET) : swap
  disque de 4 Gio plein depuis le 17/12, vidé une fois le 18/12 09:27 et plein de nouveau en 16 h, avec 3,74 Gio de RAM
  disponibles : surtout des pages froides et les pages des conteneurs bornés (Docker leur laisse autant de swap que de
  mémoire sans --memory-swap ; la surcouche Langfuse de la tour seule en permet 4,2 Gio).
- Module 586 zram-generator (systemd/zram-generator, paquet Ubuntu systemd-zram-generator 1.1.2-3), comparé à zram-tools,
  zram-config, zram-swap et zswap ([R-25], fiche 586) : rôle root zram_generator, play « Swap compressé en RAM » (vps,
  tour, tags root et zram). /dev/zram0 en zstd, min(ram / 2, 4096), priorité 100 devant le swap disque. Démarré par
  systemctl (daemon-reload puis dev-zram0.swap), sans redémarrage, sans swapoff ; jamais relancé ni arrêté. Module zram
  du noyau qui tourne (linux-modules-extra s'il manque), sinon rien n'est changé et la preuve le dit.
- Preuve : /var/lib/empire-ia/zram_<machine>.txt (0644 ; swapon, zramctl, mémoire, swappiness, zswap), recopiée dans
  etat/zram_tour.txt par le premier play et dans etat/zram_vps.txt sur le VPS. Prometheus : collecteur swap de
  node_exporter (--collector.swap, job Nomad node-exporter) ; machine:swap_zram:octets et machine:swap_zram_utilise:octets.
- roles/verite : SwapPresquePlein ne sonne plus pour des pages froides : swap > 90 % ET plus de 500 défauts de page
  majeurs par seconde pendant 15 min (node-mixin officiel). Nouvelle alerte TueFauteDeMemoire (node_vmstat_oom_kill,
  cgroups bornés compris). Objectifs anti-glissement du VPS et de la tour : pages relues et processus tués au lieu du
  swap. Objectif Sloth slo/zram.yaml (PSI full, sonde slo-zram). Tests promtool : swap_plein.yml et sloth_zram.yml.
- roles/langfuse_tour : next-server (web de Langfuse) tué chaque heure dans sa borne de 900m. Surcouche
  langfuse-memoire.yml : mem_limit 1536m, memswap_limit égal, NODE_OPTIONS=--max-old-space-size=1024 (doc Langfuse
  « Node.js memory settings »). Seul le web repart, vérifié sur /api/public/health, retour aux fichiers d'avant sinon ;
  borne réelle lue dans le cgroup du conteneur (docker/compose#13898).
- Pannes connues : docs/erreurs_connues/zram_generator.md (nouveau), verite.md (28, 29), langfuse_tour.md (3 à 5),
  node_exporter.md (12). Test : tests/test_swap_plein.py.
