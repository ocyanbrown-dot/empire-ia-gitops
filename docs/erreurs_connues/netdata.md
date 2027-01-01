# Erreurs connues : Netdata (netdata/netdata)

Base d'erreurs connues écrite avant le premier changement, selon docs/RAPPELS.md [R-15]. Le rôle netdata ne fait encore
que lire la config posée à la main (etat/netdata_config.txt) ; le passage en job Nomad suivra, avec ses propres lignes.

- Version figée : celle qui tourne, lue par le rôle (netdata -v) ; figée dans le dépôt avec le job Nomad
- Lu le : 19/12 07:58 ET, par : session nomad-partout (#239)
- Sources lues :
  - issues : `gh api -X GET search/issues` sur netdata/netdata : « netdata.conf 403 allow », « docker apparmor systemd-journal » ; lues : #11653
  - doc : streaming (clé d'API d'un parent = section [UUID] de stream.conf)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | /netdata.conf de l'agent répond « You are not allowed to access this resource » | liste allow netdata.conf from de l'agent | toutes | oui si on lit la config par l'API | 2 | 3 | 2 | fichiers lus directement dans /etc/netdata, en root | tests/test_netdata_lecture.py | netdata/netdata#11653 (lue) |
| 2 | clé d'API d'un parent recopiée dans un fichier lisible | la clé est le nom de section [UUID] de stream.conf, pas une valeur « key = » | toutes | oui sans réglage | 4 | 4 | 3 | toute UUID remplacée par « uuid retirée », valeurs des clés key, token, pass, secret, url, webhook, recipient, dsn, auth retirées ; fichier 0640 | tests/test_netdata_lecture.py | doc streaming de Netdata |
| 4 | lecture de la tour jamais écrite | ~/empire-ia de la tour est un montage sshfs que root ne lit pas | notre montage | oui sur la tour | 2 | 5 | 1 | écriture gardée par netdata_etat_lisible (dossier d'état visible par root) ; la tour sera lue par son propre chemin | tests/test_racine_essai.py | classe 1 de test_racine_essai |
| 3 | lecture absente sur une machine sans Netdata | /etc/netdata n'existe pas | toutes | oui sur le runner de Molecule et le portable | 1 | 5 | 1 | le fichier dit « netdata absent » | molecule/default/verify.yml | essai Molecule |
| 5 | clé d'API du parent écrite en clair dans le journal de démarrage (« streaming enabled (to ... with api key ...) ») | message info de Netdata au démarrage | v2.13.1 (essai du 19/12) | oui : journal de l'allocation Nomad, comme le journal systemd de l'unité aujourd'hui | 3 | 5 | 2 | la lecture de Nomad (site.yml) ne recopie du journal que les lignes error, failed ou denied, et ce message n'en contient aucune ; clé jamais dans Git | tests/test_netdata_nomad.py | essai Nomad 2.1.1 + Docker du 19/12 14:00Z |
| 6 | nom de la machine remplacé par l'identifiant du conteneur chez le parent | le conteneur n'a pas l'UTS de la machine | toutes en conteneur | oui sans réglage | 2 | 5 | 1 | [global] hostname rendu depuis attr.unique.hostname | essai du 19/12 (hostname vm lu par /api/v1/info) | essai |
| 7 | « SYSTEMD DBUS: Failed to connect to system bus » | /run/dbus de la machine non monté | toutes en conteneur | oui sans réglage | 2 | 5 | 1 | /run/dbus monté en lecture seule (lancement officiel) | aucun (bac à sable sans bus D-Bus) | essai du 19/12 |
| 8 | stream.conf illisible par l'utilisateur netdata du conteneur | gabarit de Nomad écrit en root | toutes en conteneur | oui sans réglage | 3 | 4 | 1 | uid 201 et gid 201 (netdata de l'image) sur le gabarit, 0640 | tests/test_netdata_nomad.py | id netdata de l'image v2.13.1 |
| 9 | nouveau nœud chez le parent (identité perdue) | /var/lib/netdata du conteneur vide | toutes en conteneur | oui sans réglage | 2 | 5 | 2 | /var/lib/netdata-nomad de la machine, où le rôle recopie netdata.public.unique.id une fois | tests/test_netdata_nomad.py | doc registry de Netdata |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 19/12 15:40Z | ancienne unité netdata.service encore mesurée par cAdvisor (0,023 cœur, 15:10Z à 15:40Z) à côté du conteneur Nomad en marche depuis 14:28Z | le rôle n'attend le conteneur que 2 min avant de relancer l'unité, et le passage root ne rejoue un rôle inchangé que toutes les 6 h | attente portée à 15 min ; garde de classe bascule_attente (docs/CAPA.md), tests/test_bascule_attente.py |
| 30/12 23:52Z | netdata.service relancée sur le VPS à côté du conteneur Nomad en marche depuis 5 h 36 (alerte ServiceHorsNomad) | la lecture du job sur l'API Nomad a raté, l'attente du conteneur a été sautée, et le rôle a pris « pas lu » pour « ne sert pas » | lecture réessayée 5 fois ; l'unité ne reprend que si l'API a répondu 200 ou 404 ; tests/test_netdata_api_illisible.py |
| 29/12 15:21Z | netdata.service à environ 1,1 cœur sur 4 de la tour (alerte SloBudgetEauTourSous85, #893) | 19 794 des 20 349 alarmes portaient sur des montages d'allocations Nomad, absents de la liste d'exclusion par défaut | /opt/nomad/data/alloc/* ajouté à « exclude space metrics on paths », tour seulement ; tests/test_netdata_montages_nomad.py |
