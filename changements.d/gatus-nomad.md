## 22/12 : Gatus passe du conteneur Docker posé à la main à un job Nomad (FOCUS point 3, #239)

Ocyan 19/12 : « pourquoi TOUT TOUT TOUT n'est pas un job nomad ? » ; 22/12 : « le nombre de module homemade devrait être
0 ». Gatus (le sondeur de preuves : heartbeats, alertes) était posé à la main (`docker run gatus`, aucun rôle, aucun
job, hors Nomad) : exactement le bricolage maison à remplacer par l'image officielle dans un job propre. Dernier des
trois services du soir après ntfy (74) et redis-cache (103, retiré).

- `nomad/jobs/gatus.nomad.hcl` : image officielle ghcr.io/twin/gatus épinglée par empreinte 6bde4cf3… (= exactement
  l'image qui tourne, relue le 22/12 ; aucune migration de gatus.db). `cpu_hard_limit`, cpu 100 / mémoire 96–256 (mesuré
  en direct : 0,21 % ≈ 14 MHz, 71 MiB). **Réseau host** : garde 127.0.0.1:8090 pour ses trois lecteurs, inchangés — le
  tunnel gatus-vers-tour (d'où Prometheus de la tour scrape via 18090), falcosidekick (falco_gatus_url) et le webhook
  d'alerte local (127.0.0.1:9077). Contrainte `node.unique.name = vps`.
- Deux montages : conf.d→/config en lecture seule (réécrit par le rôle gatus_preuves, ADR 0011) et le volume nommé
  existant gatus-data→/data en écriture (`type = volume`, pas `volumes = [...]` qui ferait un bind relatif et une base
  vide : bug Graphiti corrigé PR #707). gatus.db (historique d'uptime) gardé.
- Variables d'env triées : GATUS_TOKEN (seule réellement lue, substituée dans les sondes) par la variable Nomad, jamais
  dans Git ; GATUS_CONFIG_PATH=/config et GATUS_LOG_LEVEL=INFO (non secrets) dans le bloc env. **NTFY_URL, NTFY_BASIC et
  PORT dégagés** : inertes (la conf ne les lit nulle part — alerting via 127.0.0.1:9077, web.port via la conf). Restes
  morts d'un montage à la main, retirés (0 module homemade).
- Bloc « route naturelle » (identité passerelle, issue #635) comme chaque tâche.
- **Place sur le VPS, démystifiée.** Le nœud affichait 2200/2200 MHz réservés (plein « sur papier »), mais l'usage réel
  mesuré était ~920 MHz sur 4000 (77 % idle). Vérifié avant d'agir : (a) le plafond 55 % du VPS est délibéré — il garde
  Hermes (host_vars/vps.yml) : INTOUCHABLE ; (b) cAdvisor réserve 400 MHz mais ses pics de collecte le justifient (à 100
  il était freiné, 55 % de collectes réussies, mesure du 19/12 dans son job) : INTOUCHABLE. La vraie marge : **ntfy était
  sur-réservé à 200 MHz** (chapitre précédent) alors qu'il consomme 0,28 % ≈ 14 MHz → redimensionné à 100 (cap dur,
  mesuré), ce qui libère exactement les 100 MHz de gatus. Aucun autre job touché.
- Bascule à la main, sans rien couper d'avance : tant que la variable Nomad `nomad/jobs/gatus` (SOURCE_CONFD, VOLUME_DATA,
  GATUS_TOKEN ; jamais dans Git) n'est pas posée, le gabarit reste vide et rien ne démarre ; l'ancien conteneur sert. La
  bascule : copie gatus-data + conf.d, redimensionne ntfy (libère 100 MHz), arrête l'ancien conteneur
  (`docker update --restart=no gatus && docker stop gatus`), lit GATUS_TOKEN de l'ancien conteneur SANS l'afficher et le
  pose dans la variable, soumet le job.
- Retour en arrière : `nomad var purge nomad/jobs/gatus` ; `nomad job stop -purge gatus` ; attendre 40 s ; `docker update
  --restart=unless-stopped gatus` ; `docker start gatus`. L'ancien conteneur, gatus.db et conf.d sont gardés (rien
  d'effacé).
- `docs/erreurs_connues/gatus.md` (13 pannes connues, chacune avec son ticket TwiN/gatus ou hashicorp/nomad),
  `tests/test_gatus_nomad.py` (8 tests, rouges sur main faute du job, verts sur la tête), ligne gatus de
  `docs/RENOVATE_COUVERTURE.md`.
- Limite connue : la variable `nomad/jobs/gatus` est posée à la main (persistée dans Raft), pas encore par un rôle ; un
  rôle qui la repose depuis les chemins du VPS reste à faire (suivi #239), comme pour ntfy.
