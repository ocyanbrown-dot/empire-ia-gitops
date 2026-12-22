# Gatus — pannes connues avant la bascule en job Nomad

docs/PLAN_MISE_EN_SERVICE.md section 5.1. Une ligne par panne qui peut nous toucher.

- Version figée : étiquette « latest » épinglée par empreinte 6bde4cf3… (nomad/jobs/gatus.nomad.hcl) = exactement l'image
  qui tourne déjà, relue par `docker inspect gatus` et `docker image inspect` sur le VPS le 22/12 : octets identiques,
  aucune migration de gatus.db. L'image officielle ghcr.io/twin/gatus ne porte pas de version sémantique (son label
  version vaut « latest ») ; l'empreinte est le vrai épinglage.
- Lu le : 22/12 (session gatus-nomad), issues relues par `gh search issues` sur le VPS (repos TwiN/gatus et
  hashicorp/nomad).
- État réel relu sur le conteneur le 22/12 : réseau host, écoute 127.0.0.1:8090 (web.address/port de conf.d/00-base.yaml),
  montages conf.d→/config (ro) et volume nommé gatus-data→/data (rw, gatus.db root:root), seule variable lue =
  GATUS_TOKEN (alerting via 127.0.0.1:9077, pas via NTFY_URL), /health = 200.
- Gravité, probabilité, difficulté : estimations de la session, pas des mesures.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Plante au démarrage : panic() non rattrapé si l'initialisation du stockage échoue | base de données injoignable ou illisible au démarrage | ouverte | oui : si le volume gatus-data n'est pas monté ou gatus.db est illisible, le conteneur plante en boucle | 5 | 2 | 2 | montage « type = volume » du volume nommé existant (source refusée par Docker si vide/absente) ; gatus.db copié avant la bascule | tests/test_gatus_nomad.py (donnees_de_l_ancien_conteneur) ; en direct : /health | https://github.com/TwiN/gatus/issues/1793 |
| 2 | « database disk image is malformed » | fichier SQLite gatus.db corrompu | ouverte | oui si une copie de gatus.db est faite conteneur allumé (écriture en cours) | 4 | 2 | 3 | conteneur arrêté AVANT la copie du volume ; une seule copie, jamais deux Gatus sur la même base (variable attendue) | tests/test_gatus_nomad.py (rien_ne_demarre_avant_la_bascule) | https://github.com/TwiN/gatus/issues/1871 |
| 3 | Deux Gatus sur 127.0.0.1:8090, ou sur la même base | l'ancien conteneur et le job tournent ensemble | — (notre montage) | oui si l'ancien conteneur n'est pas arrêté avant la bascule | 5 | 2 | 2 | la variable nomad/jobs/gatus retient la tâche ; la bascule arrête l'ancien conteneur avant de poser la variable | tests/test_gatus_nomad.py (rien_ne_demarre_avant_la_bascule) ; en direct : /health et les lecteurs de 8090 | https://github.com/TwiN/gatus/issues/1871 |
| 4 | Un rechargement de conf invalide arrête TOUTES les sondes | conf.d réécrit en direct (par le rôle gatus_preuves) avec une erreur ; sans skip-invalid-config-update, Gatus s'arrête | ouverte | oui : conf.d est réécrit par gatus_preuves à chaque passage GitOps | 5 | 2 | 3 | conf.d monté en lecture seule, repris tel quel ; à surveiller : poser skip-invalid-config-update si une panne apparaît | en direct : /health et canari des battements | https://github.com/TwiN/gatus/issues/1838 |
| 5 | Le tableau de bord cesse de répondre quand il y a trop de sondes | beaucoup d'endpoints chargés | ouverte | possible : ~51 fichiers conf.d, beaucoup de sondes | 3 | 2 | 3 | mémoire bornée (memory_max 256), inchangé par rapport à l'ancien conteneur ; la sonde /health ne lit pas la base | tests/test_gatus_nomad.py (processeur_et_memoire) | https://github.com/TwiN/gatus/issues/1557 |
| 6 | Écritures en base perdues quand la base est injoignable (pas de file d'attente mémoire) | panne de la base pendant l'écriture des résultats | ouverte | oui si le volume gatus-data devient injoignable | 3 | 1 | 4 | volume nommé local sur le VPS (pas de réseau) ; conteneur contraint au VPS | tests/test_gatus_nomad.py (donnees_de_l_ancien_conteneur) | https://github.com/TwiN/gatus/issues/1961 |
| 7 | Sonde TCP/SSH qui lève un panic | surveillance SSH d'un endpoint | ouverte | oui : conf.d surveille des endpoints tcp/ssh (ex. portable-ssh) | 4 | 1 | 4 | conf.d repris tel quel, inchangé ; même binaire que l'ancien conteneur (même empreinte) | aucun | https://github.com/TwiN/gatus/issues/1549 |
| 8 | Erreur x509 sur un certificat auto-signé d'un endpoint surveillé | Gatus vérifie le certificat des endpoints HTTPS | ouverte | possible : certains endpoints internes en HTTPS | 2 | 2 | 3 | conf.d repris tel quel (client-config/insecure déjà posé là où il faut) ; inchangé | aucun | https://github.com/TwiN/gatus/issues/164 |
| 9 | Rechargement nécessaire quand un certificat TLS change | Gatus ne relit pas tout seul un certificat de son propre serveur | ouverte | non : notre Gatus écoute en clair sur 127.0.0.1:8090 (TLS fait par le tunnel/Traefik en amont), pas de certificat propre | 2 | 1 | 3 | web.address 127.0.0.1, pas de TLS côté Gatus | aucun | https://github.com/TwiN/gatus/issues/1153 |
| 10 | Sonde « Docker healthcheck » dans le conteneur | ancienne sonde interne de l'image | selon l'image | non : aucune HEALTHCHECK posée ; la sonde est faite par Nomad sur /health | 2 | 1 | 2 | sonde Nomad http /health à 127.0.0.1:8090 | tests/test_gatus_nomad.py (reseau_host) | https://github.com/TwiN/gatus/issues/711 |
| 11 | Le dossier /config refusé si c'est un lien symbolique | Gatus ne déréférence pas un symlink de dossier de config | ouverte | non : le chemin conf.d monté est un vrai dossier (lu le 22/12), pas un lien | 2 | 1 | 2 | montage bind du vrai dossier conf.d en lecture seule | tests/test_gatus_nomad.py (donnees_de_l_ancien_conteneur) | https://github.com/TwiN/gatus/issues/1664 |
| 12 | Allocation « healthy » mais bloquée en « pending » | réservations CPU du nœud saturées : rien à placer | Nomad 2.1.1 (la nôtre), ouverte | oui : VPS à 2200/2200 MHz réservés (plafond 55 % qui garde Hermes) | 4 | 3 | 3 | ntfy redimensionné 200→100 (mesuré 0,28 %) libère les 100 MHz de gatus ; cAdvisor (400, pics justifiés) et le plafond (Hermes) intouchables | en direct : `nomad job status gatus` (placement) | https://github.com/hashicorp/nomad/issues/28589 |
| 13 | Pas de borne dure sur le CPU du conteneur | sans cpu_hard_limit, la part CPU n'est qu'un poids, pas un plafond | Nomad, ouverte (option docker --cpus demandée) | oui si un emballement de Gatus mangeait le CPU réservé à Hermes | 3 | 1 | 3 | cpu_hard_limit = true : Gatus ne dépasse jamais 100 MHz | tests/test_gatus_nomad.py (processeur_et_memoire) | https://github.com/hashicorp/nomad/issues/17863 |

Risques sans ticket officiel trouvé (levés avant la bascule, session gatus-nomad 22/12) :

- Réseau host : publier un port le mettrait sur l'IP publique du VPS. SANS OBJET : pas de bloc network ; Gatus se lie
  lui-même à 127.0.0.1:8090 d'après sa conf, et le réseau host garde cette boucle locale pour le tunnel gatus-vers-tour
  (Prometheus de la tour via 18090), falcosidekick (falco_gatus_url) et le webhook d'alerte local (127.0.0.1:9077).
- Retour à une version plus ancienne : SANS OBJET, la version épinglée est exactement l'image qui tourne (même empreinte) ;
  gatus.db est copié avant.
- Utilisateur du conteneur : le job tourne en root (défaut de l'image, User vide), comme l'ancien conteneur (gatus.db
  appartient à root:root) : aucun décalage de droits.
- Variables mortes : NTFY_URL, NTFY_BASIC, PORT étaient posées sur l'ancien conteneur mais la conf ne les lit nulle part
  (alerting via 127.0.0.1:9077, web.port via la conf). Dégagées du job (l'ancien conteneur gardé pour le retour arrière).
