# Couverture de Renovate : chaque module installé par ce dépôt a sa version figée là où Renovate la voit

Décision d'Ocyan (issue #21) : sans version figée et déclarée, aucun outil ne peut dire qu'un correctif officiel existe.
Ce tableau liste chaque module que les rôles et les jobs Nomad de ce dépôt installent, où sa version est écrite, et si
Renovate la voit. Il est gardé à jour par tests/test_renovate_couverture.py (chaque module que Renovate voit doit être
nommé ici ; chaque point d'installation des rôles doit avoir une version vue, ou une exception écrite avec sa raison).

Mis à jour le 19/12 (UTC).

## Compte

| | avant (main du 19/12) | après cette PR |
|---|---|---|
| modules installés par les rôles et les jobs Nomad (hors paquets apt) | 47 | 47 |
| vus par Renovate et montables | **34** | **46** |
| pas vus | 13 | 1 (falcosidekick) |

Avant : 24 valeurs annotées « # renovate: » trouvées par les motifs de renovate.json, dont 3 que Renovate ne pouvait pas
monter correctement (HolmesGPT, statsd-exporter, exporteur de Prefect, voir plus bas), plus 13 dépendances lues par les
gestionnaires intégrés de Renovate (9 paquets pip de requirements-racine.txt, 4 collections de requirements.yml).
Les actions GitHub des workflows (gestionnaire github-actions) ne sont pas comptées : elles ne sont pas installées sur
les machines.

## Modules installés par les rôles et les jobs Nomad

« Gestionnaire » : regex = motif customManagers de renovate.json (ligne « # renovate: » juste au-dessus de la valeur) ;
pip_requirements et ansible-galaxy = gestionnaires intégrés de Renovate.

| module | où la version est écrite | datasource | machines | vu par Renovate | pourquoi |
|---|---|---|---|---|---|
| prometheus/prometheus | roles/verite/defaults/main.yml (prometheus_version) | github-releases | tour | oui | regex |
| prometheus/alertmanager | roles/verite/defaults/main.yml (alertmanager_version) | github-releases | tour | oui | regex |
| prometheus/blackbox_exporter | roles/verite/defaults/main.yml (blackbox_version) | github-releases | tour | oui | regex |
| slok/sloth | roles/verite/defaults/main.yml (sloth_version) | github-releases | tour | oui | regex |
| github/github-mcp-server | roles/coordination_github/defaults/main.yml (github_mcp_version) | github-releases | VPS | oui | regex |
| onllm-dev/onWatch | roles/onwatch/defaults/main.yml (onwatch_version) | github-releases | VPS | oui | regex |
| jqlang/jq | roles/hermes_config/defaults/main.yml (jq_version) | github-releases | VPS | oui | regex |
| rea-agents | roles/hermes_config/defaults/main.yml (hermes_rea_version) | npm | VPS | oui | regex ; le paquet est posé par amorcage/lot8b.sh, le rôle ne fait que le lancer |
| juanfont/headscale | roles/headscale_serveur/defaults/main.yml (headscale_version) | github-releases | VPS | oui | regex ; l'installation passe par un .deb posé à la main (headscale_deb), pas par cette variable |
| caddyserver/caddy | roles/headscale_serveur/defaults/main.yml (caddy_version) | github-releases | VPS | oui | regex ; paquet officiel du dépôt apt de caddyserver, version figée dans apt (caddy=<version>) |
| prefect (PyPI) | roles/prefect_worker/defaults/main.yml (prefect_version) | pypi | tour | oui | regex |
| uv (PyPI) | roles/prefect_worker/defaults/main.yml (uv_version) | pypi | tour | oui | regex |
| paramiko (PyPI) | roles/prefect_worker/defaults/main.yml (paramiko_version) | pypi | tour, VPS | oui | regex |
| bertopic (PyPI) | roles/prefect_worker/defaults/main.yml (prefect_bertopic_version) | pypi | tour | oui | regex |
| scrapling | roles/outils_utilisateur/defaults/main.yml (scrapling_version) | pypi | tour | oui | regex |
| trufflesecurity/trufflehog | roles/outils_utilisateur/defaults/main.yml (trufflehog_version) | github-releases | VPS, tour | oui (**avant : non**) | version écrite dans l'adresse d'une liste ; passée dans une variable annotée, somme liée par trufflehog_sha256_version |
| benbjohnson/litestream | roles/outils_utilisateur/defaults/main.yml (litestream_version) | github-releases | VPS, tour | oui (**avant : non**) | même cause, même correction |
| restic/restic | roles/outils_utilisateur/defaults/main.yml (restic_version) | github-releases | VPS, tour | oui (**avant : non**) | même cause, même correction |
| yt-dlp/yt-dlp | roles/outils_utilisateur/defaults/main.yml (yt_dlp_version) | github-releases | VPS, tour | oui | regex ; binaire autonome « yt-dlp » (sans préfixe « v » dans l'étiquette), somme liée par yt_dlp_sha256_version ; module 395, sonde canari-yt-dlp |
| cli/cli (GitHub CLI « gh ») | roles/outils_utilisateur/defaults/main.yml (gh_version) | github-releases | chaque nœud (~/.local/bin) | oui | regex ; binaire NICHÉ dans l'archive (gh_<ver>_linux_amd64/bin/gh), extrait par item.membre + --strip-components=2 (item.strip) ; somme liée par gh_sha256_version ; any-to-any, fin du band-aid du jeton collé à la main |
| cloudflare/pint | roles/outils_utilisateur/defaults/main.yml (pint_version) | github-releases | VPS, tour | oui | regex ; binaire « pint-linux-amd64 » à la racine de l'archive (item.membre, sans strip), installé sous « pint » ; somme liée par pint_sha256_version ; barrière CI anti-sélecteur-mort (.github/workflows/pint.yml) |
| mitogen (VPS) | roles/ansible_pull/defaults/main.yml (gitops_mitogen_version) | pypi | VPS | oui (**avant : non**) | variable sans ligne « # renovate: » |
| mitogen (tour) | roles/ansible_pull_tour/defaults/main.yml (ansible_pull_tour_mitogen_version) | pypi | tour | oui (**avant : non**) | variable sans ligne « # renovate: » |
| @musistudio/claude-code-router | roles/claude_code_router/defaults/main.yml (ccr_version) | npm | VPS (rôle éteint) | oui (**avant : non**) | aucune version (npm prenait la dernière) ; figée à 3.1.6 |
| hashicorp/nomad (Windows) | roles/portable_windows/defaults/main.yml (nomad_version_windows) | github-releases | portable | oui | regex ; attention : win_unzip garde l'ancien nomad.exe (creates), docs/erreurs_connues/portable_windows.md ligne 3 |
| prometheus-community/windows_exporter | roles/portable_windows/defaults/main.yml (windows_exporter_version) | github-releases | portable | oui | regex |
| astral-sh/uv (Windows) | roles/portable_windows/defaults/main.yml (uv_version_portable) | github-releases | portable | oui | regex |
| prefect (Windows) | roles/portable_windows/defaults/main.yml (prefect_version_portable) | pypi | portable | oui | regex |
| paramiko (Windows) | roles/portable_windows/defaults/main.yml (paramiko_version_portable) | pypi | portable | oui | regex |
| trufflesecurity/trufflehog (Windows) | roles/portable_windows/defaults/main.yml (trufflehog_version_portable) | github-releases | portable | oui | regex ; somme liée par trufflehog_portable_sha256_version |
| git-for-windows/git (MinGit) | roles/portable_windows/defaults/main.yml (mingit_version_portable) | github-releases | portable | oui | regex ; somme liée par mingit_portable_sha256_version |
| tailscale/tailscale (Windows) | roles/portable_windows/defaults/main.yml (tailscale_version_windows) | github-releases | portable | oui (**avant : non**) | « latest » ; figée à 1.106.6 (installée seulement si Tailscale manque) |
| hashicorp/nomad-autoscaler | nomad/jobs/autoscaler.nomad.hcl (locals, autoscaler_version) | github-releases | tour (job Nomad) | oui (**avant : non**) | version écrite dans l'adresse de l'artefact ; somme liée par autoscaler_sha256_version |
| prometheus/node_exporter | nomad/jobs/node-exporter.nomad.hcl (locals, node_exporter_version) | github-releases | chaque machine Linux (job Nomad system) | oui | version écrite dans l'adresse de l'artefact ; somme liée par node_exporter_sha256_version |
| prom/node-exporter | nomad/jobs/node-exporter.nomad.hcl (locals, node_exporter_image) | docker | tour et VPS (groupe docker du job system) | oui | empreinte figée ; même version que le binaire du groupe binaire (test test_image_et_binaire_meme_version_vus_par_renovate) |
| netdata/netdata | nomad/jobs/netdata.nomad.hcl (locals, netdata_image) | docker | machines où Netdata est un enfant (job Nomad system, meta.netdata) | oui | empreinte figée ; version recopiée de celle qui tournait (v2.13.1, etat/netdata_config.txt) |
| falcosecurity/falcosidekick | nomad/jobs/falcosidekick.nomad.hcl (locals, falcosidekick_version) | github-releases | chaque machine où Falco tourne (job Nomad system, meta.falco) | oui | version écrite dans l'adresse de l'artefact ; somme liée par falcosidekick_sha256_version |
| falcosecurity/falcosidekick (image) | nomad/jobs/falcosidekick.nomad.hcl (locals, falcosidekick_image) | docker | machines de Falco avec Docker (groupe docker du job system) | oui | empreinte figée ; même version que le binaire du groupe binaire (test test_image_et_binaire_meme_version_vus_par_renovate) |
| openpolicyagent/conftest | nomad/jobs/canari-conftest.nomad.hcl (locals, conftest_image, étiquette@sha256) | docker | tour (job canari-conftest, module 158) | oui | regex, étiquette@empreinte ; même version que CONFTEST_VERSION de ci/verifs.sh |
| aquasecurity/trivy | nomad/jobs/trivy.nomad.hcl (locals, trivy_version) | github-releases | tour et VPS (job Nomad) | oui | somme officielle par le fichier checksums de la même version (artifact) |
| ghcr.io/slok/sloth | nomad/jobs/verite-sloth.nomad.hcl (locals, sloth_image, étiquette@sha256) | docker | placé par Nomad (job verite-sloth) | oui | même étiquette que sloth_version du rôle verite (tests/test_verite_nomad.py) |
| ghcr.io/pfnet-research/alertmanager-to-github | nomad/jobs/verite-issues.nomad.hcl (locals, atg_image, étiquette@sha256) | docker | tour (job verite-issues) | oui | règle 11 de la charte, module 582 |
| prometheus/blackbox_exporter (job) | nomad/jobs/verite-blackbox.nomad.hcl (locals, blackbox_version) | github-releases | tour (job verite-blackbox) | oui | même version que blackbox_version du rôle verite, qui télécharge et vérifie le binaire |
| ghcr.io/backstage/backstage | nomad/jobs/backstage.nomad.hcl (locals, backstage_image) | docker | tour (job Nomad) | oui | regex, étiquette@empreinte (2e motif du gestionnaire des jobs Nomad, 19/12) ; image plus publiée depuis 1.55.2 (backstage #37229), docs/erreurs_connues/backstage.md ligne 1 |
| postgres (Backstage) | nomad/jobs/backstage.nomad.hcl (locals, postgres_image) | docker | tour (job Nomad) | oui | regex, étiquette@empreinte ; image qui garde des données : montée approuvée à la main (tableau de Renovate) |
| registry (registre local d'images) | nomad/jobs/registre-images.nomad.hcl (locals, registre_image) | docker | tour (job Nomad) | oui | regex, étiquette@empreinte ; image qui garde des données (images construites) : montée approuvée à la main (tableau de Renovate) |
| node (construction de Backstage) | nomad/jobs/backstage-image.nomad.hcl (locals, node_image) | docker | tour (job Nomad batch) | oui | regex, étiquette@empreinte ; même Node majeur (24) que le FROM du Dockerfile officiel de backstage/app |
| ghcr.io/google/cadvisor | nomad/jobs/cadvisor.nomad.hcl (locals, cadvisor_image, étiquette@sha256) | docker | tour et VPS (job Nomad system, groupe docker) | oui | regex, étiquette@empreinte ; même version que cadvisor_version (tests/test_cadvisor_nomad.py) |
| google/cadvisor | nomad/jobs/cadvisor.nomad.hcl (locals, cadvisor_version) | github-releases | portable_linux (job Nomad system, groupe binaire) | oui | version écrite dans l'adresse de l'artefact ; somme liée par cadvisor_sha256_version (la release ne publie pas de fichier de sommes) |
| prefecthq/prefect | nomad/jobs/prefect-worker.nomad.hcl (locals, prefect_image, étiquette@sha256) | docker | portable_linux (job Nomad system, groupe conteneur) | oui | regex des jobs Nomad, étiquette@empreinte ; même Prefect (3.9.8) que les workers raw_exec de la tour et du portable Windows |
| trufflesecurity/trufflehog (conteneur) | nomad/jobs/prefect-worker.nomad.hcl (locals, trufflehog_version) | github-releases | portable_linux (artifact du groupe conteneur) | oui | version écrite dans l'adresse de l'artefact ; somme liée par trufflehog_sha256_version (fichier de sommes de la release) |
| ghcr.io/vllm-project/semantic-router/vllm-sr | nomad/jobs/vllm-sr.nomad.hcl (locals, vllm_sr_image, étiquette@sha256) | docker | hors du VPS, là où Docker est installé (job Nomad, 19/12) | oui | regex des jobs Nomad, étiquette@empreinte ; changement de version seulement après lecture des pannes connues (docs/erreurs_connues/vllm_semantic_router.md) |
| ghcr.io/tjhop/prometheus-mcp-server | nomad/jobs/prometheus-mcp.nomad.hcl (locals, prometheus_mcp_image, étiquette@sha256) | docker | tour (job Nomad, 19/12) | oui | regex des jobs Nomad, étiquette@empreinte ; à v0.19.0 stable l'image change de nom (ghcr.io/prometheus/prometheus-mcp) : changer depName à la main (docs/erreurs_connues/prometheus_mcp.md, ligne 8) |
| zepai/knowledge-graph-mcp | roles/graphiti_tour/defaults/main.yml (graphiti_tour_image_mcp) | docker | tour | oui | regex, étiquette@empreinte |
| zepai/knowledge-graph-mcp | nomad/jobs/graphiti.nomad.hcl et graphiti-preuve.nomad.hcl (local graphiti_image_mcp, même valeur dans les deux) | docker | tour (jobs Nomad, 19/12) | oui | regex des jobs Nomad, étiquette@empreinte |
| @modelcontextprotocol/inspector | nomad/jobs/prometheus-mcp-canari.nomad.hcl (local inspector_version) | npm | tour ou portable (job Nomad périodique, 19/12) | oui | regex des jobs Nomad, version exacte |
| smallstep/step-cli | nomad/jobs/canari-route.nomad.hcl (image du canari de la route naturelle) | docker | tour ou portable (job Nomad périodique, 20/12) | oui | empreinte figée (issue #635) |
| openbao/openbao | nomad/jobs/openbao.nomad.hcl, canari-openbao.nomad.hcl (coffre des secrets et ses canaris) | docker | tour (volume openbao-donnees) ; canaris tour ou portable (20/12) | oui | empreinte figée (issue #643) |
| binwiederhier/ntfy | nomad/jobs/ntfy.nomad.hcl (local.ntfy_image) | docker | vps | oui | image qui garde des données (messages, comptes) : montée approuvée à la main |
| ghcr.io/twin/gatus | nomad/jobs/gatus.nomad.hcl (local.gatus_image) | docker | vps | oui (empreinte) | image qui garde des données (gatus.db, historique uptime) : épinglée par empreinte, étiquette « latest » car l'image officielle n'a pas de semver ; montée approuvée à la main |
| falkordb/falkordb | roles/graphiti_tour/defaults/main.yml (graphiti_tour_image_falkordb) | docker | tour | oui (**avant : non**) | un commentaire séparait la ligne « # renovate: » de la valeur ; image qui garde des données : montée approuvée à la main |
| ghcr.io/berriai/litellm | nomad/jobs/porte-litellm.nomad.hcl (locals, litellm_image) | docker | VPS (job Nomad, 21/12) | oui | regex, étiquette@empreinte |
| redis | nomad/jobs/porte-litellm.nomad.hcl (locals, redis_image) | docker | VPS (job Nomad, 21/12) | oui | regex ; image qui garde des données : montée approuvée à la main |
| robustadev/holmes | roles/holmes_garde/defaults/main.yml (holmes_garde_version) | docker | VPS | oui (**avant : non**) | la valeur lue commençait par le nom de l'image (« robustadev/holmes:0.49.0 ») : Renovate ne pouvait pas la monter |
| prom/statsd-exporter | roles/langfuse_tour/defaults/main.yml (langfuse_tour_statsd_version) | docker | tour | oui (**avant : non**) | empreinte dans une variable à part : Renovate aurait monté l'étiquette et gardé l'ancienne empreinte (donc l'ancienne image) |
| prefecthq/prometheus-prefect-exporter | roles/prefect_serveur/defaults/main.yml (prefect_exporteur_version) | docker | tour | oui (**avant : non**) | même cause, même correction |
| ansible-core, cffi, cryptography, jinja2, markupsafe, packaging, pycparser, pyyaml, resolvelib (9) | roles/gitops_racine/files/requirements-racine.txt | pypi | VPS, tour (root) ; nœuds des commandes de session (rôle repartiteur, même fichier) | oui | pip_requirements ; fichier produit par uv pip compile avec empreintes |
| artis3n.tailscale, ansible.windows, community.windows, community.general (4) | requirements.yml | galaxy-collection | contrôleurs | oui | ansible-galaxy |
| falcosecurity/falcosidekick | roles/falco/defaults/main.yml (falcosidekick_url_archive, vide) | github-releases | VPS, tour | **non** | l'adresse est passée par amorcage/lot9b.sh, qui lit la dernière 2.x chez GitHub au lancement ; à faire, voir plus bas |

## À faire

| module | où | pourquoi pas dans cette PR |
|---|---|---|
| falcosecurity/falcosidekick | roles/falco | la liste des versions et le nom des archives sont sur GitHub, injoignable depuis la session qui a écrit cette PR (le proxy Go n'a aucune étiquette de version de falcosidekick). À figer à la version qui tourne, lue sur la machine (« falcosidekick --version »), avec falcosidekick_version annotée et les deux adresses construites à partir d'elle |
| agentgateway/agentgateway | amorcage/lot4.sh (V=v1.8.1, somme en dur) | posé par un script d'amorçage, pas par un rôle ; à ramener dans un rôle (bascule_glm le suppose posé) avec une variable annotée |
| honcho-ai | amorcage/etape5.sh (2.11.0) | même cause |
| ansible-core du venv utilisateur | amorcage/etape6.sh (V=2.21.7) | même cause ; la version de root est déjà suivie (requirements-racine.txt) |
| gitleaks | binaire ~/.local/bin/gitleaks attendu par masque_connecteur et etat_runtime | posé hors des rôles, aucune version figée sur les machines (molecule/default/vars/main.yml fige gitleaks_version 8.30.1 pour les essais seulement, hors des motifs de renovate.json) |
| Python des outils uv du portable | roles/portable_windows/tasks/prefect.yml (--python 3.12) | version mineure seulement ; elle suit le Python du VPS (renovate.json, règle python) |

## Paquets apt (hors périmètre)

Installés depuis le dépôt de leur éditeur ou d'Ubuntu, sans version figée : falco, nomad (Linux, dépôt HashiCorp),
osquery, prometheus-node-exporter, atop, bpftune, etckeeper, git, python3-venv, curl, openssh-server. Ils suivent les
mises à jour d'apt ; Renovate ne les voit pas. Figer l'un d'eux passerait par une ligne « paquet=version » annotée,
décision à prendre module par module.

## Règles posées par cette PR (tests/test_renovate_couverture.py)

1. Chaque tâche qui installe de l'extérieur (get_url, win_get_url, win_package, npm, pip, « tool install ») dépend d'une
   variable que Renovate voit, sauf les exceptions écrites dans le test avec leur raison.
2. Aucune adresse de version (GitHub, HashiCorp, Tailscale) ne contient « latest » ni une version écrite en dur.
3. Un artefact Nomad prend sa version dans un « locals » annoté.
4. Une image Docker se lance par « nom:{{ variable }} », la variable valant « étiquette@sha256:… » ; jamais d'empreinte
   dans une variable à part, jamais le nom de l'image dans la valeur lue par Renovate.
5. Une somme SHA-256 écrite en dur a sa variable <outil>_sha256_version, égale à la version figée : une PR de Renovate
   qui monte la version sans relire la somme officielle reste rouge.
6. Ce tableau nomme chaque module que Renovate voit.
