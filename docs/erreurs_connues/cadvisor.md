# Erreurs connues : cAdvisor (google/cadvisor)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT l'installation, selon docs/RAPPELS.md [R-15] et
docs/PLAN_MISE_EN_SERVICE.md section 5.1. Une ligne par panne qui peut nous toucher.

- Version figée : v0.61.1 (nomad/jobs/cadvisor.nomad.hcl : image ghcr.io/google/cadvisor 0.61.1@sha256:4929b70e…,
  binaire cadvisor-v0.61.1-linux-amd64, sha256 6d7cbf33…)
- Lu le : 19/12 01:25 ET, par : session cadvisor (issue #21)
- Sources lues :
  - issues : `gh api -X GET search/issues -f q='repo:google/cadvisor <termes> is:issue'` avec les termes « high cpu
    usage », « swap memory systemd », « docker_only false systemd service », « cgroup v2 swap », « kmsg »,
    « disable_metrics disk du cpu », « housekeeping_interval », « wsl », « cgroup v2 memory », « cgroupns » ; 52 titres
    lus, 7 issues lues en entier (2212, 2523, 3683, 3728, 3772, 3823, 3860)
  - dépôt au commit 5310e963 (14/12/2026) : README (options de lancement), docs/runtime_options.md,
    docs/storage/prometheus.md, cmd/cadvisor.go (mesures coupées par défaut), deploy/Dockerfile, entrypoint.sh,
    healthcheck.sh
  - notes de version : la page des releases n'est pas lisible depuis cette session (403) ; somme du binaire calculée
    sur le fichier officiel de la release
  - essai : binaire v0.61.1 lancé avec nos options, puis le job sous Nomad 1.10.5 en mode dev (groupe binaire placé,
    groupe docker écarté sans Docker), service trouvé par Prometheus 3.17.0 avec l'étiquette machine (19/12 06:28Z)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | cAdvisor lui-même prend du CPU (7 % d'un cœur sur 2 cœurs, 15 % à 5 s de collecte) | relevé de chaque cgroup toutes les 1 s par défaut | toutes | oui : VPS 2 cœurs plafonné à 30 % | 3 | 4 | 2 | --housekeeping_interval=30s, --max_housekeeping_interval=60s, mesures lourdes coupées ; Nomad cpu 100 | tests/test_cadvisor_nomad.py (options_unites_systemd_et_cout_bas) | google/cadvisor#2523, #1774 |
| 2 | du et find de 13 s par conteneur | mesure disk (place de chaque couche de conteneur) | toutes | oui : disque dur de la tour | 3 | 3 | 3 | disk coupé (--disable_metrics), place disque lue par node_exporter | tests/test_cadvisor_nomad.py | google/cadvisor#2212 |
| 3 | CPU élevé avec beaucoup de fichiers ouverts | mesure process (lit /proc de chaque cgroup) | toutes | oui si allumée | 3 | 2 | 3 | process reste coupé (liste par défaut de cAdvisor gardée) | tests/test_cadvisor_nomad.py | google/cadvisor#3233 |
| 4 | aucune mesure de swap quand cAdvisor tourne dans un conteneur sur cgroup v2 | cgroup du conteneur au lieu de celui de la machine | cgroup v2, cAdvisor en conteneur | oui, possible sur la tour et le VPS (Ubuntu, cgroup v2) | 4 | 2 | 4 | cgroupns = "host" et /sys monté en lecture seule (README) ; preuve : l'objectif slo/cadvisor.yaml lit le CPU des unités systemd, pas seulement up | sloth_cadvisor.yml (promtool) | google/cadvisor#3823 |
| 5 | « mountpoint for cpu not found » au démarrage du conteneur, Ubuntu 24.04 cgroup v2 | montages de cgroup du conteneur | v0.49+ sur Ubuntu 24.04 | à lire au premier passage : tour et VPS sous Ubuntu | 4 | 2 | 2 | cgroupns = "host", privileged (README) ; job en échec visible dans Nomad et preuve installe/démarre (copies 3) | niveaux.yml (preuve nomad) | google/cadvisor#3683 (ouverte) |
| 6 | plus aucune mesure des conteneurs avec Docker 29 et le pilote de stockage overlayfs | changement de pilote de stockage de Docker 29 | v0.53+, Docker 29 | à lire : version de Docker de la tour et du VPS jamais relue ici ; les unités systemd (le but) restent mesurées | 2 | 2 | 3 | aucun réglage ; l'objectif vérifie les unités systemd, pas les conteneurs | aucun | google/cadvisor#3860 (ouverte) |
| 7 | fabrique docker non enregistrée après une mise à jour | changement de client Docker de cAdvisor | v0.54.1 | non en 0.61.1 lue en essai (fabrique Raw toujours là pour les unités systemd) ; à relire à chaque montée de Renovate | 2 | 2 | 3 | version figée, montée par Renovate seulement | aucun | google/cadvisor#3772 (ouverte) |
| 8 | refus au démarrage : permission sur /sys/fs/cgroup/user.slice d'un autre utilisateur | cAdvisor lancé sans root | toutes | non : root (raw_exec sous l'agent Nomad, ou conteneur privilégié) | 3 | 1 | 2 | aucun « user » dans la tâche raw_exec | tests/test_cadvisor_nomad.py | google/cadvisor#3728 (ouverte) |
| 9 | conteneur marqué « unhealthy » par Docker | la vérification de l'image lit localhost:<port> ; nous écoutons sur le maillage | toutes (healthcheck.sh de l'image) | oui sans réglage | 1 | 5 | 1 | healthchecks { disable = true } dans la tâche docker (Nomad ne lit pas cette vérification) | tests/test_cadvisor_nomad.py | deploy/healthcheck.sh |
| 10 | le portable Windows sans cAdvisor | cAdvisor ne lit que les cgroups de Linux | toutes | oui, voulu : windows_exporter le mesure | 1 | 5 | 1 | contrainte kernel.name = linux avec sa raison | tests/test_cadvisor_nomad.py | README |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 19/12 17:58Z | collecte de cAdvisor en délai dépassé sur le VPS (55 % réussies) et la tour (0 %) | part Nomad de 100 MHz avec cpu_hard_limit : cAdvisor au plafond (108,7 et 145,5 MHz), freiné 1 553 s et 10 168 s par heure (garde_derive.txt, mesures nomad_client_allocs_cpu_*) | part du groupe docker portée à 400 MHz ; tests/test_cadvisor_part.py |
| 19/12 23:05Z | collecte de cAdvisor de la tour en délai dépassé (0 échantillon, 18 à 27 s pour un délai de 10 s), puis OOM (code 137) ; objectif prometheus-collecte du module 357 à budget négatif | étiquettes Docker copiées sur chaque série (container_label_*, ~100 par série, union de tous les conteneurs) : /metrics de 31,9 Mo pour 9 797 séries ; option par défaut de cAdvisor, docs/runtime_options.md « Container labels » (google/cadvisor#2327 pour son interaction avec docker_env_metadata_whitelist) | --store_container_labels=false dans cadvisor_args ; tests/test_cadvisor_etiquettes.py |
