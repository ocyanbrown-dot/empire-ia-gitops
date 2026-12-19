# Erreurs connues : falco (falcosecurity/falco et falcosecurity/falcosidekick)

Base d'erreurs connues (Known Error Database, ITIL 4), [R-15], écrite avant le passage de falcosidekick en job Nomad
system ([F-27], docs/NOMAD_PARTOUT.md lot B). Falco lui-même (falco-modern-bpf.service du paquet) reste pour un lot
suivant : il lui faut les montages de l'hôte et le mode privilégié, que le pilote docker de nos clients n'a pas.

- Version figée : falcosidekick 2.35.1 (nomad/jobs/falcosidekick.nomad.hcl, somme SHA-256 relue dans checksums.txt de
  la release le 19/12 06:08Z ; 2.35.2 et 2.36.0 absents le même jour) ; avant : « dernière 2.x » lue par le lot
- Lu le : 19/12 06:10Z, par : session nomad-partout (#239)
- Sources lues :
  - notes de version : CHANGELOG.md de l'archive 2.35.1 (2.31.0 à 2.35.0 : aucun changement des clés listenaddress,
    listenport, webhook ; 2.35.0 corrige une course entre plusieurs sorties, PR#1390)
  - doc Nomad : variables (accès automatique de la tâche à nomad/jobs/<job>, <job>/<groupe>, <job>/<groupe>/<tâche>
    seulement, aucun sous-chemin)
  - issues : la recherche d'issues du dépôt falcosidekick n'est pas lisible d'ici (robots refusés) ; à relire par gh api
  - essai : Nomad 2.1.1 en mode dev, 19/12 06:10Z : gabarit rendu, sortie Webhook active, 127.0.0.1:2801/healthz 200,
    alerte Warning reçue par un faux Gatus avec le jeton

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | deux falcosidekick sur le port 2801 (unité et job) : le job sort et redémarre sans fin | l'unité tient le port | toutes | oui pendant la bascule | 3 | 4 | 2 | le rôle arrête l'unité quand le job existe, la masque seulement si 127.0.0.1:2801/healthz répond, sinon la relance ; port statique 2801 réservé dans Nomad | tests/test_falcosidekick_nomad.py | essai du 19/12 |
| 2 | variable Nomad écrasée par l'autre machine : l'allocation du VPS perd sa clé gatus_vps et repart sans sortie Webhook | passage root limité à une machine (--limit) ; un PUT entier efface la clé de l'autre | notre rôle | oui sans garde | 4 | 4 | 3 | chaque machine relit la variable, n'ajoute que sa clé et écrit avec ?cas= (409 si l'autre a écrit entre deux) | tests/test_falcosidekick_nomad.py | revue de la bascule |
| 3 | variable absente : le gabarit attend, la tâche ne démarre jamais | jeton vide dans l'environnement du passage root | notre rôle | oui sur une machine sans EMPIRE_GATUS_TOKEN | 3 | 2 | 2 | aucune écriture sans jeton ; l'unité continue de servir tant que 127.0.0.1:2801/healthz ne répond pas pour le job | tests/test_falcosidekick_nomad.py | doc Nomad (gabarit nomadVar bloquant) |
| 4 | sous-chemin de variable par machine illisible par le job | accès automatique limité à 4 chemins exacts | Nomad 1.7 et plus | oui si on avait fait nomad/jobs/falcosidekick/vps | 3 | 3 | 3 | une seule variable nomad/jobs/falcosidekick, une clé par machine | aucun | doc Nomad variables (lue le 19/12) |
| 5 | job placé sur une machine sans Falco : relais inutile | contrainte par système d'exploitation seulement | notre job | non : meta.falco = "oui" posée par le rôle falco là où il installe Falco | 1 | 2 | 1 | contrainte ${meta.falco} | tests/test_falcosidekick_nomad.py | revue |
| 6 | course entre plusieurs sorties configurées | défaut corrigé dans 2.35.0 (PR#1390) | avant 2.35.0 | non : 2.35.1, une seule sortie (Webhook) | 2 | 1 | 3 | version figée 2.35.1 | aucun | CHANGELOG 2.35.0 |
| 7 | bloc check du service Nomad en échec sans raison | hashicorp/nomad #28813 | 2.1.x | non : aucun bloc check, santé par task_states | 2 | 3 | 3 | aucun bloc check | aucun | hashicorp/nomad#28813 (déjà dans node_exporter.md) |
| 8 | dépôt apt de Falco refusé sur une machine neuve (« python3-debian is not installed ») | ansible.builtin.deb822_repository demande python3-debian | toutes | oui, sur toute machine neuve (vu sur Ubuntu WSL2 du portable le 19/12 pour le dépôt de HashiCorp) | 3 | 2 | 1 | install_python_debian: true (option officielle du module) | tests/test_python_debian.py | passage de la tour du 19/12 06:54Z (etat/resume_gitops_tour.txt) |
| 9 | conteneur falcosidekick qui ne lit pas sa config : « permission denied » sur /secrets/config.yaml | l'image tourne en utilisateur 1234, le gabarit de Nomad écrit en root avec 0600 | image officielle | oui sans réglage | 3 | 5 | 1 | uid = 1234 et gid = 1234 dans le bloc template du groupe docker, 0600 gardé | tests/test_falcosidekick_nomad.py (docker_image_officielle_tenue_a_sa_part) | Config.User de l'image 2.35.1 lu le 19/12 (docker image inspect) ; essai Nomad 2.1.1 + Docker du 19/12 09:46Z : config lue, sortie Webhook active |
| 10 | alerte refusée par falcosidekick : « Please send a valid request body » | corps sans uuid, source ou hostname | 2.35.1 | non pour Falco (il envoie un corps complet) ; oui pour un canari écrit à la main | 2 | 2 | 2 | canari avec le corps complet de Falco (uuid, source, hostname, output_fields) | essai du 19/12 09:47Z : alerte Warning reçue par un faux Gatus avec le jeton | essai Nomad 2.1.1 + Docker |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 19/12 07:44Z | passage root du VPS en échec : « Failed to mask unit: File /etc/systemd/system/falcosidekick.service already exists » ; play arrêté avant node_exporter | systemd masque par un lien dans /etc/systemd/system ; notre unité y est déjà (posée par le rôle) | unité désactivée et arrêtée, jamais masquée ; garde de classe masque_unite_posee (docs/CAPA.md), tests/test_masque_unite_posee.py |
| 19/12 15:40Z | même bascule que netdata (2 min d'attente du conteneur avant de relancer l'unité), vue par la garde de classe | attente plus courte que le premier démarrage du conteneur, rôle inchangé rejoué toutes les 6 h seulement | attente portée à 15 min ; garde bascule_attente, tests/test_bascule_attente.py |
