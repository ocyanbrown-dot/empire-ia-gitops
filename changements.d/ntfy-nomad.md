## 22/12 : ntfy (74) passe du conteneur Docker du VPS à un job Nomad (FOCUS point 3, [F-27], [R-23], #239)

Ocyan 19/12 03:38Z : « pourquoi TOUT TOUT TOUT n'est pas un job nomad ? ». ntfy était le dernier service d'alertes hors
Nomad (docs/NOMAD_PARTOUT.md, lot D). Reprend le travail préparé par la session essai/claude, corrigé sur le vrai
conteneur (`docker inspect ntfy` sur le VPS le 22/12 : la disposition réelle n'était pas celle supposée).

- `nomad/jobs/ntfy.nomad.hcl` : image officielle binwiederhier/ntfy v2.38.4 épinglée par empreinte (921f9adc… =
  exactement l'image qui tournait, aucune migration de base), `cpu_hard_limit`, cpu 200 / mémoire 64–256, sonde
  /v1/health, contrainte `node.unique.name = vps` (bases SQLite, Traefik, départ du tunnel ntfy-vers-tour tous sur le
  VPS). Même adresse Docker fixe 172.16.4.2 sur le réseau ntfy_default : le tunnel, Gatus (canari-ntfy) et ntfy.env ne
  changent pas. Mêmes étiquettes Traefik que l'ancien conteneur : la route publique reste `ntfy.srv1928513.hstgr.cloud`.
- Deux montages `bind` (et non `volumes`, qui recréerait une source vide) : `etc/server.yml` en lecture seule sur
  /etc/ntfy/server.yml (auth-default-access: deny-all conservé) et `data/` sur /var/lib/ntfy (cache.db des messages,
  user.db des comptes, tous deux sous /var/lib/ntfy d'après server.yml). Corrige la supposition « trois montages dont
  /var/cache/ntfy » du patch d'origine, que le vrai conteneur n'a pas.
- Bloc « route naturelle » (identité passerelle, issue #635) comme chaque tâche.
- Bascule à la main, sans rien couper d'avance : tant que la variable Nomad `nomad/jobs/ntfy` (réseau, chemins, nom
  public ; jamais dans Git) n'est pas posée, le gabarit reste vide et rien ne démarre ; l'ancien conteneur sert. La
  bascule arrête le conteneur `ntfy` SEUL (`docker stop ntfy`, jamais `docker compose down` : le même compose porte
  aussi headscale-proxy, à ne pas toucher), copie cache.db + user.db, pose la variable, soumet le job.
- Retour en arrière : `nomad var purge nomad/jobs/ntfy` ; `nomad job stop -purge ntfy` ; attendre 40 s ; `docker update
  --restart=always ntfy` ; `docker start ntfy`. L'ancien conteneur et ses bases sont gardés (rien d'effacé).
- `docs/erreurs_connues/ntfy.md` (12 pannes connues, chacune avec son ticket), `tests/test_ntfy_nomad.py` (7 tests,
  rouges sur main faute du job, verts sur la tête), ligne ntfy de `docs/RENOVATE_COUVERTURE.md`.
- Limite connue : la variable `nomad/jobs/ntfy` est posée à la main (persistée dans Raft), pas encore par un rôle comme
  pour porte-litellm ; un rôle qui la repose depuis les chemins du VPS reste à faire (suivi #239).
