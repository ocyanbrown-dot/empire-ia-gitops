# ntfy (74) — pannes connues avant la bascule en job Nomad

docs/PLAN_MISE_EN_SERVICE.md section 5.1. Une ligne par panne qui peut nous toucher.

- Version figée : v2.38.4 (nomad/jobs/ntfy.nomad.hcl, empreinte 921f9adc… = exactement l'image qui tourne déjà, relue
  par `docker inspect ntfy` et `docker image inspect` sur le VPS le 22/12 : octets identiques, aucune migration de base)
- Lu le : 21/12 21:40 ET (recherche d'origine, session essai/claude) ; vérifié sur le vrai conteneur le 22/12 (session ntfy-nomad)
- Sources lues :
  - issues : `gh api search/issues`, repo:binwiederhier/ntfy, termes « docker healthcheck », « database is locked »,
    « cache-file sqlite », « permission denied docker », « behind-proxy rate limit », « iOS upstream-base-url »,
    « auth-file », « memory », « visitor limit 429 », « attachment cache » ; 14 issues ouvertes et lues (les plus longues
    en partie seulement). hashicorp/nomad : #28813 et #28867
  - notes de version : v2.37.2 à v2.38.4
  - doc : docs/install.md (Docker), docs/config.md (cache, proxy, Health checks), au tag v2.38.4
  - failles connues : Trivy non lancé
- Gravité, probabilité, difficulté : estimations de la session, pas des mesures.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Ne démarre pas : « unable to open database file: no such file or directory » ou « user database directory /var/lib/ntfy does not exist or is not accessible » | dossier de cache-file ou d'auth-file pas monté, ou pas accessible à l'utilisateur du conteneur | vue de 2.0.0 à nos jours | oui : la bascule remonte /var/lib/ntfy (cache.db + user.db) | 5 | 3 | 1 | deux montages « bind » (server.yml en lecture seule, /var/lib/ntfy), refusés par Docker si la source manque ; chemins lus sur l'ancien conteneur | tests/test_ntfy_nomad.py (donnees_de_l_ancien_conteneur) | https://github.com/binwiederhier/ntfy/issues/628 ; https://github.com/binwiederhier/ntfy/issues/1276 ; https://github.com/binwiederhier/ntfy/issues/1625 |
| 2 | Publication refusée, HTTP 500, code 50001 « database is locked » ou « database table is locked » | écritures SQLite en même temps | vue en 2022, puis en 2.13.0 sous Docker ; #1391 fermée sans cause trouvée | oui : alertes en rafale, et surtout deux ntfy sur la même base | 5 | 2 | 3 | une seule copie, jamais à côté de l'ancien (variable attendue). Si l'erreur apparaît : cache-startup-queries (WAL, busy_timeout) dans server.yml, doc « Message cache » | tests/test_ntfy_nomad.py (rien_ne_demarre_avant_la_bascule) ; en direct : canari-ntfy | https://github.com/binwiederhier/ntfy/issues/498 ; https://github.com/binwiederhier/ntfy/issues/561 ; https://github.com/binwiederhier/ntfy/issues/1391 |
| 3 | Conteneur « unhealthy », et Traefik ne le sert plus, alors que ntfy marche | sonde écrite dans l'image, fixée sur localhost:80 | 2.0.1 ; retirée ensuite, aucun HEALTHCHECK dans le Dockerfile de v2.38.4 | non avec cette image | 3 | 1 | 2 | sonde faite par Nomad sur /v1/health, à l'adresse du conteneur | tests/test_ntfy_nomad.py (sonde_de_sante) | https://github.com/binwiederhier/ntfy/issues/635 |
| 4 | Ne démarre pas : « exec /sbin/docker-init: no such file or directory » | option init: true de Docker, binaire absent de l'hôte | selon l'installation de Docker | non : option init pas posée, inutile sans sonde dans le conteneur | 4 | 1 | 1 | aucun init dans le job | aucun | https://github.com/binwiederhier/ntfy/issues/1496 |
| 5 | Boucle derrière Traefik, puis HTTP 429 (code 42901) | upstream-base-url égal à base-url : ntfy s'envoie ses propres demandes | 1.26.0 ; ntfy refuse ce réglage depuis | non : server.yml (lu le 22/12) ne pose pas upstream-base-url ; base-url = https://ntfy.srv1928513.hstgr.cloud, behind-proxy: true | 4 | 1 | 2 | server.yml repris tel quel, en lecture seule | aucun | https://github.com/binwiederhier/ntfy/issues/334 |
| 6 | iPhone jamais réveillé, message visible seulement en ouvrant l'application | demande à ntfy.sh perdue pendant une coupure réseau, aucun nouvel essai | 2.37.0, ouverte | peu probable : server.yml ne pose pas upstream-base-url, donc pas de relais iOS par ntfy.sh | 4 | 2 | 5 | aucun réglage n'existe ; canari-ntfy ne la voit pas (il s'arrête à « accepté ») | aucun | https://github.com/binwiederhier/ntfy/issues/2196 |
| 7 | Avis « New message » venus d'inconnus sur iPhone | même base-url et même sujet qu'un autre serveur : même sujet chez ntfy.sh | 2.38.3, ouverte | non : le nom public est à nous (ntfy.srv1928513.hstgr.cloud), inchangé | 2 | 1 | 3 | HOTE = le nom public actuel, inchangé | aucun | https://github.com/binwiederhier/ntfy/issues/2275 |
| 8 | Jeton valide refusé, HTTP 401, de quelques minutes à plus de 80 | relecture de la base des comptes après une connexion réussie, selon l'auteur du ticket | 2.27.0, ouverte | peu probable : auth par nom et mot de passe, le ticket parle des jetons | 4 | 1 | 4 | aucun jeton ajouté | canari-ntfy (en direct) | https://github.com/binwiederhier/ntfy/issues/1972 |
| 9 | Utilisateur déclaré par NTFY_AUTH_USERS absent | version sans cette fonction ; et le « $ » du mot de passe haché est mangé par le fichier de déploiement | avant 2.14.0 pour la fonction ; « $ » : toutes | non : comptes gardés dans user.db, aucun compte dans le job | 3 | 1 | 2 | aucun compte ni mot de passe dans le job | aucun | https://github.com/binwiederhier/ntfy/issues/1416 |
| 10 | Serveur ouvert à tous sans avertissement | clé mal écrite dans server.yml ignorée en silence : auth-default-access reste à read-write | toutes, ouverte (lu dans le code par l'auteur, pas reproduit) | oui si server.yml est retouché ou absent | 5 | 1 | 5 | server.yml repris tel quel (auth-default-access: deny-all, lu le 22/12), monté en lecture seule ; --config explicite : fichier absent = refus de démarrer | tests/test_ntfy_nomad.py (donnees_de_l_ancien_conteneur) | https://github.com/binwiederhier/ntfy/issues/2034 |
| 11 | Sonde HTTP lancée bien plus souvent que son intervalle, de plus en plus | sondes du fournisseur nomad qui s'accumulent | Nomad 2.1.1 (la nôtre), ouverte | oui : ce job garde sa sonde, demandée par la consigne ; plusieurs jobs du dépôt s'en passent pour cette raison | 2 | 4 | 3 | /v1/health ne lit pas la base, cpu_hard_limit borne le coût ; si le CPU monte : retirer le bloc check et passer health_check à task_states | aucun | https://github.com/hashicorp/nomad/issues/28813 |
| 12 | Tâche marquée « running » alors que son conteneur est arrêté, après un redémarrage de l'agent Nomad | gabarit qui attend une variable absente | Nomad 2.1.1, ouverte (vue sur un job batch) | oui si nomad/jobs/ntfy est effacée pendant que le job tourne | 4 | 1 | 4 | la variable reste posée tant que le job sert ; le retour en arrière l'efface et arrête le job ensemble | canari-ntfy (en direct) | https://github.com/hashicorp/nomad/issues/28867 |

Risques sans ticket officiel trouvé (levés avant la bascule, session ntfy-nomad 22/12) :

- Adresse fixe : Docker n'accepte ipv4_address que sur un réseau dont le sous-réseau a été choisi. VÉRIFIÉ : réseau
  ntfy_default, sous-réseau 172.16.4.0/24, passerelle .1 ; l'ancien ntfy est à .2, headscale-proxy à .3. Le job reprend .2.
- Retour à une version plus ancienne : ntfy fait évoluer ses bases au démarrage (db/schema/schema.go). SANS OBJET : la
  version épinglée est exactement l'image qui tourne (même empreinte) ; de plus les deux bases sont copiées avant.
- Utilisateur du conteneur : le job tourne en root (défaut de l'image, User vide), comme l'ancien conteneur (cache.db et
  user.db appartiennent à root:root) : aucun décalage de droits au retour.
- Le docker-compose.yml de ~/empire-ia/ntfy porte AUSSI headscale-proxy (interdit de toucher) : la bascule n'agit que sur
  le conteneur « ntfy » (docker stop ntfy), jamais « docker compose down » qui arrêterait headscale-proxy.
- Message trop long (code 40041) : docs/erreurs_connues/verite.md, ligne 26.

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
