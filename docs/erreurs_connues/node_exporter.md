# Erreurs connues : node_exporter (prometheus/node_exporter)

Base d'erreurs connues (Known Error Database, ITIL 4), [R-15], écrite avant le passage en job Nomad system ([F-27],
docs/NOMAD_PARTOUT.md lot B).

- Version figée : 1.13.1 (nomad/jobs/node-exporter.nomad.hcl, somme SHA-256 relue dans sha256sums.txt de la release le
  19/12) ; avant : paquet Ubuntu prometheus-node-exporter (1.7.0 sur Ubuntu 24.04, rôle node_exporter)
- Lu le : 19/12 05:50Z, par : session nomad-partout (#239)
- Sources lues :
  - issues : gh api search/issues sur prometheus/node_exporter : « systemd collector dbus », « systemd collector high
    cpu », « textfile permission », « listen-address multiple », « nomad » ; lues : #1970, #3755
  - notes de version : CHANGELOG 1.12.x (aucun changement cassant) ; 1.13.x pas lu dans la copie servie
  - doc : README (collecteur systemd désactivé par défaut, filtres unit-include et unit-exclude)
  - essai : Nomad 2.1.1 en mode dev, 19/12 05:51Z
- Mise à jour 19/12 11:30 ET (session swap-plein, Claude) : collecteur swap (preuve du module 586). Sources : README et
  CHANGELOG de main, collector/swap_linux.go (node_swap_size_bytes, node_swap_used_bytes) ; gh api search/issues
  « "/proc/swaps" » (0), « swap collector » (25, titres).

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | deux node_exporter sur le port 9100 (unité du paquet et job) : le job sort et redémarre sans fin | l'unité du paquet tient le port | toutes | oui pendant la bascule | 3 | 4 | 2 | le rôle arrête l'unité quand le job existe, la masque seulement si 127.0.0.1:9100 répond, sinon la relance ; port statique 9100 réservé dans Nomad | tests/test_node_exporter_nomad.py | essai du 19/12 |
| 2 | machine sans node_exporter : Prometheus perd la mesure de CPU (alerte MachineSansMesure) | job jamais placé (meta.maillage_ip absente) et unité masquée | notre rôle | oui si une machine n'a pas sa meta | 4 | 2 | 2 | masque seulement après la réponse de 127.0.0.1:9100 ; sinon unité relancée au même passage | tests/test_node_exporter_nomad.py | revue de la bascule |
| 3 | collecteur systemd en échec : « couldn't get dbus connection », collectes de 40 à 300 s | systemd ne répond plus, pression mémoire (OOM) | ouverte | à vérifier sur chaque machine : node_scrape_collector_success{collector="systemd"} ; l'essai du 19/12 ne l'a pas prouvé (bac à sable sans systemd) | 3 | 2 | 3 | aucun ; à lire dans Prometheus après la bascule | à écrire avec l'alerte hors Nomad | prometheus/node_exporter#1970 (lue) |
| 4 | node_filesystem_readonly faux (1 sur un système en écriture), device_error « permission denied » | lecture des systèmes de fichiers par un utilisateur non root | 1.12.0 et 1.12.1, correctif pas confirmé | faible : aucune règle ni alerte ne lit node_filesystem_readonly (grep du dépôt, 19/12) | 2 | 3 | 3 | tâche en nobody, comme le paquet (utilisateur prometheus) | aucun | prometheus/node_exporter#3755 (lue) |
| 5 | dossier du collecteur textfile absent : « failed to read textfile collector directory » | dossier créé par le paquet Ubuntu seulement | toutes | oui sur un nouveau client Linux sans le paquet (portable WSL2) : mesures empire_gitops absentes, collecteur en erreur, le reste sert | 2 | 3 | 2 | le rôle node_exporter crée le dossier là où il est joué | aucun | essai du 19/12 05:51Z |
| 6 | binaire non exécutable après téléchargement | Nomad ne rend pas exécutable un artefact qui n'est pas une archive | ouverte | non : la release est une archive tar.gz | 3 | 1 | 2 | archive officielle | essai du 19/12 | hashicorp/nomad#2676 (titre) |
| 7 | conteneur refusé par Docker : « path / is mounted on / but it is not a shared or slave mount » | -v /:/host:ro,rslave du README demande que / soit partagé sur la machine | toutes | non sur nos machines si / est partagé (défaut de systemd) ; oui dans un bac à sable sans systemd (essai du 19/12 : / privé, refus ; mount --make-rshared /, tâche en marche) | 3 | 1 | 2 | groupe docker seulement sur les clients où Docker est sain (tour, VPS, sous systemd) ; WSL2 (portable_linux, 19/12 18:17Z, 17 échecs) : / privé même sous systemd, complément racine-partagee.conf de l'unité docker (ExecStartPre=mount --make-rshared /), rôle nomad (tests/test_wsl_racine_partagee.py) ; ancien chemin gardé : le rôle relance l'unité du paquet tant que 127.0.0.1:9100 ne répond pas | essai du 19/12 09:26Z | essai Nomad 2.1.1 + Docker 29.10.1 |
| 8 | diskstats sans propriétés udev : « Failed to open directory, disabling udev device properties » path=/run/udev/data | l'image n'a pas /run/udev ; --path.rootfs ne déplace pas ce chemin | toutes en conteneur | oui en conteneur : étiquettes de disque perdues | 2 | 5 | 1 | --path.udev.data=/host/run/udev/data | tests/test_node_exporter_nomad.py | essai du 19/12 09:26Z (journal de la tâche) |
| 9 | collecteur systemd en conteneur à 0 : « couldn't get dbus connection: An AppArmor policy prevents this sender from sending this message » | l'image n'a pas de bus (réglé par DBUS_SYSTEM_BUS_ADDRESS sur /host) ; puis le profil AppArmor docker-default d'Ubuntu refuse le message Hello à D-Bus | toutes en conteneur sous AppArmor | oui : VPS, lu le 19/12 10:30Z (etat/nomad_lecture.txt, allocation 7d569b49) | 3 | 5 | 2 | DBUS_SYSTEM_BUS_ADDRESS=unix:path=/host/run/dbus/system_bus_socket et security_opt apparmor=unconfined (comme le binaire en raw_exec remplacé ; nobody, / en lecture seule) | tests/test_node_exporter_nomad.py (collecteur_systemd_hors_du_profil_apparmor_de_docker) | prometheus/node_exporter#3117 (lue), lecture du VPS |
| 11 | séries node_filesystem_* en double sur /run/user : « was collected before with the same name and label values » | /run/user monté deux fois sous WSL2 | WSL2 | oui : portable_linux, lu le 19/12 10:30Z (allocation 719e8897) ; les autres séries servent | 2 | 5 | 2 | aucun encore | aucun | prometheus/node_exporter#2805 (ouverte, titre) |
| 10 | image non tirée : 429 Too Many Requests de registry-1.docker.io | limite de Docker Hub pour les tirages anonymes, par adresse IP | toutes | faible : un tirage par machine et par version (tour, VPS) ; vu dans le bac à sable dont l'adresse est partagée | 2 | 2 | 2 | empreinte figée (même image partout, aucun tirage répété) ; restart en mode delay | aucun | essai du 19/12 09:24Z |
| 12 | collecteur swap absent ou refusé (« unknown long flag '--collector.swap' ») | collecteur ajouté en 1.10.0, éteint par défaut | avant 1.10.0 (paquet Ubuntu 1.7.0) | non pour le job (1.13.1) ; oui si l'unité du paquet revenait : le drapeau n'est posé que dans le job Nomad | 2 | 1 | 2 | --collector.swap dans node_exporter_args du job seulement, jamais dans /etc/default/prometheus-node-exporter | tests/test_swap_plein.py | CHANGELOG 1.10.0 « swaps: Add new collector #3428 » ; README (Disabled by default : swap) |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 19/12 15:40Z | même bascule que netdata (2 min d'attente du conteneur avant de reprendre l'unité du paquet), vue par la garde de classe | attente plus courte que le premier démarrage du conteneur, rôle inchangé rejoué toutes les 6 h seulement | attente portée à 15 min ; garde bascule_attente, tests/test_bascule_attente.py |
| 24/12 05:14Z | portable4 sans mesure : up = 0, collectes coupées à 10 s, TacheNomadAuBoutDeSaPart | 100 MHz tenus par cpu_hard_limit = 5 % d'un cœur d'un Pentium N3540 ; collecteur systemd au-delà de 25 s | groupe docker_cpu_lent à 600 MHz, test_processeur_lent_a_sa_propre_part |
