# Erreurs connues : rôle langfuse_tour (statsd_exporter, prometheus/statsd_exporter, image prom/statsd-exporter)

Base d'erreurs connues, [R-15]. Écrite le 18/12 au soir (19/12 UTC, issue #21) quand l'empreinte de l'image est passée
dans la même valeur que l'étiquette. L'image ne change pas : même étiquette v0.31.0, même empreinte.

- Version figée : roles/langfuse_tour/defaults/main.yml (langfuse_tour_statsd_version)
- Lu le : 18/12 21:40 ET, par : session Renovate (Claude)
- Sources lues : renovate.json (motif « étiquette@sha256 ») ; titres seulement.
- Mise à jour 19/12 11:30 ET (session swap-plein, Claude) : borne mémoire du web. Sources : langfuse-docs
  (content/self-hosting/deployment/infrastructure/containers.mdx, configuration/scaling.mdx, health-readiness-endpoints.mdx),
  docker/docs (resource_constraints.md, --memory-swap) ; gh api search/issues sur langfuse/langfuse : « heap out of memory »
  (18), « langfuse-web OOMKilled » (1), « max-old-space-size » (16), « NODE_OPTIONS » (22), titres ; docker/compose :
  « memswap_limit » (41, #13898 et #11160 lues). Surcouche à la main lue sur le VPS (services/langfuse/docker-compose.override.yml).

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Renovate monte l'étiquette, l'empreinte reste l'ancienne, Docker garde l'ancienne image | empreinte dans une variable à part | avant le 19/12 | oui, corrigé ici | 3 | 5 | 4 | étiquette@empreinte dans une seule valeur | tests/test_renovate_couverture.py (test_images_docker_etiquette_et_empreinte_ensemble) | notre installation |
| 2 | Correspondances StatsD refusées par une nouvelle version | format du fichier de correspondances | toute montée majeure | oui : compteurs des files de Langfuse | 2 | 2 | 3 | majeures approuvées à la main (renovate.json) | à écrire | titres seulement |
| 3 | Web de Langfuse (next-server) tué chaque heure dans sa borne mémoire (CONSTRAINT_MEMCG, ~900 Mo) | borne de 900m posée à la main sans régler Node, dont le tas par défaut (1,7 Gio) dépasse la borne | toutes | oui : tour, 19/12 05:32, 06:33, 07:34, 08:35 ET | 3 | 5 | 2 | surcouche langfuse-memoire.yml : mem_limit 2560m (1536m : encore 3 morts par heure le 22/12, pic mesuré 2 042 Mio, issue #730), memswap_limit égal, NODE_OPTIONS=--max-old-space-size=1024 (doc Langfuse « Node.js memory settings ») ; web relancé seul, retour aux fichiers d'avant s'il ne répond pas sur /api/public/health | tests/test_swap_plein.py ; alerte TueFauteDeMemoire (outils/tests_prometheus/swap_plein.yml) | doc langfuse-docs (containers.mdx, scaling.mdx) ; langfuse/langfuse#13287 (worker, même cause) |
| 4 | memswap_limit lu par docker inspect mais pas posé dans le cgroup (memory.swap.max reste max) | Docker Engine 27.2.0 sur cgroup v2 | 27.2.0 au moins (la tour a Docker 29.10.1) | à vérifier : borne lue dans le cgroup du conteneur à chaque passage | 2 | 2 | 4 | memory.max et memory.swap.max lus dans le conteneur et écrits au constat langfuse_web_memoire | constat du passage (résumé ansible-pull) | docker/compose#13898 |
| 5 | Un « docker compose up » fait à la main sans la surcouche remet 900m | la surcouche n'est lue que si elle est passée | toutes | oui, possible | 2 | 3 | 2 | le passage relit les fichiers du conteneur web (étiquette config_files) et le relance avec la surcouche si elle manque | tests/test_swap_plein.py | notre installation |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 19/12 18:13Z | web Langfuse (next-server) tué par le noyau dans sa borne (CONSTRAINT_MEMCG) à 11:17, 11:26, 11:38 et 12:15 ET, Ocyan les voit à l'écran de la tour | borne de 900m sans réglage de Node (corrigée par la surcouche langfuse-memoire.yml, appliquée au passage fini à 12:42 ET) ; sans relevé lisible, personne ne voyait si la nouvelle borne tenait | etat/oom_tour.txt réécrit à chaque passage : docker inspect (HostConfig.Memory, NODE_OPTIONS), oom_kill de memory.events du conteneur, journal du noyau sur 3 h (ou « illisible »), plus gros consommateurs ; tests/test_oom_tour.py |
