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

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | deux node_exporter sur le port 9100 (unité du paquet et job) : le job sort et redémarre sans fin | l'unité du paquet tient le port | toutes | oui pendant la bascule | 3 | 4 | 2 | le rôle arrête l'unité quand le job existe, la masque seulement si 127.0.0.1:9100 répond, sinon la relance ; port statique 9100 réservé dans Nomad | tests/test_node_exporter_nomad.py | essai du 19/12 |
| 2 | machine sans node_exporter : Prometheus perd la mesure de CPU (alerte MachineSansMesure) | job jamais placé (meta.maillage_ip absente) et unité masquée | notre rôle | oui si une machine n'a pas sa meta | 4 | 2 | 2 | masque seulement après la réponse de 127.0.0.1:9100 ; sinon unité relancée au même passage | tests/test_node_exporter_nomad.py | revue de la bascule |
| 3 | collecteur systemd en échec : « couldn't get dbus connection », collectes de 40 à 300 s | systemd ne répond plus, pression mémoire (OOM) | ouverte | à vérifier sur chaque machine : node_scrape_collector_success{collector="systemd"} ; l'essai du 19/12 ne l'a pas prouvé (bac à sable sans systemd) | 3 | 2 | 3 | aucun ; à lire dans Prometheus après la bascule | à écrire avec l'alerte hors Nomad | prometheus/node_exporter#1970 (lue) |
| 4 | node_filesystem_readonly faux (1 sur un système en écriture), device_error « permission denied » | lecture des systèmes de fichiers par un utilisateur non root | 1.12.0 et 1.12.1, correctif pas confirmé | faible : aucune règle ni alerte ne lit node_filesystem_readonly (grep du dépôt, 19/12) | 2 | 3 | 3 | tâche en nobody, comme le paquet (utilisateur prometheus) | aucun | prometheus/node_exporter#3755 (lue) |
| 5 | dossier du collecteur textfile absent : « failed to read textfile collector directory » | dossier créé par le paquet Ubuntu seulement | toutes | oui sur un nouveau client Linux sans le paquet (portable WSL2) : mesures empire_gitops absentes, collecteur en erreur, le reste sert | 2 | 3 | 2 | le rôle node_exporter crée le dossier là où il est joué | aucun | essai du 19/12 05:51Z |
| 6 | binaire non exécutable après téléchargement | Nomad ne rend pas exécutable un artefact qui n'est pas une archive | ouverte | non : la release est une archive tar.gz | 3 | 1 | 2 | archive officielle | essai du 19/12 | hashicorp/nomad#2676 (titre) |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
