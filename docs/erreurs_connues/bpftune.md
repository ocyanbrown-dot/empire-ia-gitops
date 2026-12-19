# Erreurs connues : rôle bpftune (oracle/bpftune)

Base d'erreurs connues, [R-15]. Écrite le 19/12 06:10Z (issue #121) avant l'installation sur le VPS du build officiel
(commit d5d9f60). Sources lues : titres des issues de oracle/bpftune (recherche GitHub du 19/12), issue #121.

- Version figée : commit d5d9f60 (archive bpftune-d5d9f60-noble.tgz, empreinte figée dans roles/bpftune/defaults/main.yml)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Un greffon de réglage ne se charge pas (« BPF load for tuner failed: Invalid argument », route_table) | noyau ou BTF sans le point d'accroche attendu | selon le noyau | possible : noyau Hostinger ; /sys/kernel/btf/vmlinux présent (issue #121) | 2 | 3 | 2 | le service continue avec les autres greffons ; la sonde preuve-bpftune-vps lit seulement « actif » | à écrire (journal du service lu après la mise en route) | oracle/bpftune #149, #146, #147 |
| 2 | « could not open /proc/sys/net/core/netdev_budget » (EACCES) dans un espace de noms réseau | bpftune suit les espaces de noms des conteneurs | toutes | possible : Docker sur le VPS | 1 | 3 | 2 | rien : message sans effet sur l'hôte | à écrire | oracle/bpftune #239 |
| 3 | Binaire installé au mauvais endroit | chemin d'installation du Makefile | anciennes versions | non : l'archive contient /usr/sbin/bpftune, vérifié (issue #121) | 2 | 1 | 1 | creates /usr/sbin/bpftune | tests/test_bpftune_vps.py | oracle/bpftune #231 |
| 4 | Archive modifiée ou remplacée sur le disque | archive hors dépôt | toutes | oui : rangée à la main le 18/12 | 4 | 1 | 2 | installation seulement si l'empreinte sha256 est celle figée par commit | tests/test_bpftune_vps.py | notre installation |
| 5 | « Unable to enable service bpftune.service » : update-rc.d refuse /etc/init.d/bpftune | la cible install du Makefile officiel pose un script OpenRC (src/bpftune.initd, sans en-tête LSB) ; systemctl enable le passe à systemd-sysv-install | toutes (build depuis les sources) | oui : passage root du VPS en échec le 19/12 08:07Z | 3 | 5 | 2 | script exclu de l'extraction et retiré avant l'activation ; seule l'unité systemd de l'archive démarre bpftune | tests/test_bpftune_sans_openrc.py | oracle/bpftune src/Makefile et src/bpftune.initd (lus le 19/12) |
