# Erreurs connues : zram-generator (systemd/zram-generator)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT l'installation, selon docs/RAPPELS.md [R-15].
Module 586, rôle root zram_generator (Ocyan 19/12 16:01Z, swap plein de la tour : « tu vas réglé ça »).

- Version figée : paquet Ubuntu 24.04 universe systemd-zram-generator 1.1.2-3 (candidat lu par apt-cache policy le
  19/12) ; amont 1.2.1 (Cargo.toml de main). Réglages : roles/zram_generator/defaults/main.yml.
- Lu le : 19/12 11:20 ET, par : session swap-plein (Claude)
- Sources lues :
  - issues : gh api search/issues sur systemd/zram-generator (97 issues en tout) : « swap priority » (15), « modprobe »
    (9), « ubuntu » (7), « daemon-reload » (16), « zstd » (22), « OOM » (1), « swapoff » (2) ; corps lus : #77, #78,
    #119, #156, #205, #221, #222, #226, #230, #241
  - doc : README de main (tl;dr : daemon-reload puis démarrer l'appareil, sans redémarrage ; drop-ins dans
    zram-generator.conf.d) ; zram-generator.conf(5) du paquet 1.1.2-3 (swap-priority 100 par défaut, zram-size
    min(ram / 2, 4096)) ; paquet ouvert : aucun postinst, /etc/modules-load.d/20-zram-generator.conf, unité
    systemd-zram-setup@.service ; noyau : Documentation/admin-guide/blockdev/zram.rst, mm/zswap.rst, sysctl/vm.rst
  - noyau Ubuntu : config-6.8.0-155-generic lue (CONFIG_ZRAM=m, CONFIG_ZSWAP=y éteint par défaut, CONFIG_PSI=y,
    CONFIG_CRYPTO_ZSTD=m) ; zram.ko absent de linux-modules-6.8.0-155-generic (il est dans linux-modules-extra)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | « systemctl start /dev/zram0 » attend jusqu'au délai (« Job for dev-zram0.device timed out ») | module zram pas chargé : l'appareil n'arrive jamais | toutes | oui : zram.ko est dans linux-modules-extra, absent d'un noyau « virtual » ou d'une machine neuve | 3 | 3 | 3 | modinfo d'abord ; linux-modules-extra du noyau qui tourne installé s'il est proposé ; modprobe zram avant de démarrer dev-zram0.swap ; sinon rien n'est changé et la preuve dit « module zram absent » | tests/test_swap_plein.py (modprobe avant le démarrage) | #221, #222 |
| 2 | compression-algorithm=zstd refusé, l'appareil n'est pas créé | module zstd du noyau pas chargé | 0.2.0 (corrigé ensuite : le générateur charge crypto-*) | peu : 1.1.2 charge le module, zstd est en module chez Ubuntu | 2 | 2 | 3 | modprobe zstd aussi | tests/test_swap_plein.py | #77, #53 |
| 3 | « Cannot change disksize for initialized device » : la relance échoue, swap perdu | relance de systemd-zram-setup@zram0 sur un appareil déjà en service | toutes | oui si on relançait après un changement de taille | 4 | 2 | 3 | jamais de relance ni d'arrêt : state started seulement ; un changement de réglage sert au prochain démarrage | tests/test_swap_plein.py (aucun restarted, stopped, swapoff) | #119, #78 |
| 4 | reset-device échoue parfois à l'arrêt, l'appareil reste | --reset-device sort en 1 | toutes | non : le rôle n'arrête jamais zram | 2 | 1 | 4 | aucun arrêt par le rôle | tests/test_swap_plein.py | #226 |
| 5 | drop-in en lien symbolique ignoré : « No configuration found », aucun appareil | le générateur ne suit pas les liens de zram-generator.conf.d | 1.2.x au moins | non : fichier ordinaire posé par template | 3 | 1 | 4 | template (fichier ordinaire), jamais de lien | tests/test_swap_plein.py | #241 |
| 6 | pages compressées deux fois (zswap devant zram) | zswap allumé par le noyau | noyaux avec zswap par défaut | non : Ubuntu 6.8 a CONFIG_ZSWAP_DEFAULT_ON éteint ; l'état de zswap est écrit dans la preuve | 2 | 1 | 2 | zswap relu à chaque passage (/sys/module/zswap/parameters/enabled) | preuve etat/zram_<machine>.txt | #156 |
| 7 | machine figée 30 à 60 s quand zram se remplit | zram plein, plus rien à sortir, flush des caches | toutes | possible si la mémoire manque vraiment | 3 | 2 | 3 | taille par défaut min(ram / 2, 4096) (pas ram entier) ; swap disque gardé derrière zram ; alerte SwapPresquePlein sur les pages relues et objectif Sloth zram-pression-memoire (PSI full) | outils/tests_prometheus/swap_plein.yml, sloth_zram.yml | #230 |
| 8 | deux gestionnaires sur /dev/zram0 (zram-tools zramswap.service et zram-generator) | les deux prennent zram0 | toutes | non lu sur nos machines : relu à chaque passage | 3 | 1 | 3 | zramswap.service actif = rien changé, dit dans la preuve | tests/test_swap_plein.py | doc du paquet zram-tools |
| 9 | service pas lancé au démarrage | générateur non relu, config absente | 1.x | à surveiller : le paquet charge zram par modules-load.d et le générateur crée l'unité au démarrage | 2 | 2 | 2 | preuve réécrite à chaque passage root (ACTIF ou PAS ACTIF) ; preuve de la charte : node_swap_size_bytes de /dev/zram0 | règles des niveaux (fiche 586) | #205 |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 19/12 12:51 ET | /dev/zram0 en lzo-rle sur la tour alors que le réglage dit zstd (etat/zram_tour.txt) ; swap disque et zram pleins | l'appareil existait déjà quand le fichier de réglage a été posé : « started » ne le refait pas. Essai du 19/12 (PR 594) : swapoff puis relance de systemd-zram-setup@zram0 échoue dans Molecule (« control process exited with error code »), le swap zram ne revient pas et le passage suivant échoue | rien changé : la bascule attend une méthode qui passe Molecule (ou le prochain redémarrage de la tour, qui prend zstd) |
