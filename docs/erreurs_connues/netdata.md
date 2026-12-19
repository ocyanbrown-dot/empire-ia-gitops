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

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
