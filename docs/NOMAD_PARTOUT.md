# Nomad partout : chaque service des 3 machines devient un job Nomad, sauf le socle

Ocyan 19/12 03:38Z : « enfaite pourquoi TOUT TOUT TOUT n'est pas un job nomad? nomad/autoscaler devrait toujours avoir
une grip sur tout au complet. » ; 03:26Z : « Nomad, il devrait être autonome. Puis respecter les limites. »
Règle : docs/FOCUS.md [F-27], docs/RAPPELS.md [R-23]. Issue #239. FOCUS point 3 (l'eau).

Garde en CI (test `hors_nomad_exception`, ci/regles/regles.py) : un service posé par un rôle hors Nomad n'est admis que
dans ci/regles/hors_nomad_exceptions.txt avec la catégorie `socle` (nom dans `RE_SOCLE`) ou `maison` (raison qui cite
l'issue de son remplaçant). Les services officiels qui étaient des exceptions jusqu'au 19/12 sont dans
ci/regles/hors_nomad_reclasses.txt (lot B, C ou D, job cible), liste figée qui ne fait que descendre ; ceux d'avant
la règle du 18/12 restent dans ci/regles/hors_nomad_a_migrer.txt.

## Ce qui a été lu, et quand

- Comptabilité CPU de systemd par unité, fenêtre de 30 min, relevé du 18/12 23:05 ET : etat/eau_cause_vps.txt et
  etat/eau_cause_tour.txt.
- Jobs Nomad en cours, relevé du 19/12 04:00Z (etat/nomad_lecture.txt) : prefect-worker (VPS, tour, portable),
  autoscaler, backstage, graphiti, verite-blackbox, verite-sloth (tour). Un seul serveur Nomad : la tour.
- Portable (Windows) : agent Nomad en tâche planifiée EmpireIA-Nomad, windows_exporter en service Windows (MSI),
  sshd ; rôle portable_windows. Le client Linux WSL2 est le chantier #237.

Ce relevé ne voit que les unités qui ont pris du CPU dans la fenêtre ; il ne remplace pas l'alerte en direct (étape 2
du plan ci-dessous).

## A. Socle : reste hors de Nomad, raison écrite

Un job ne peut pas porter ce qui fait tourner Nomad ou l'installe.

| service | machines | raison |
|---|---|---|
| noyau, systemd, journald, dbus, cron, logind | toutes | système d'exploitation sous l'agent Nomad |
| ssh / sshd | toutes | accès d'Ansible (contrôleur de la tour) et d'Ocyan, y compris quand Nomad est en panne |
| dockerd, containerd | VPS, tour | pilote docker de Nomad : l'agent en dépend |
| tailscaled, headscale | toutes ; headscale sur le VPS | maillage par lequel les clients parlent au serveur Nomad (100.64.0.0/10) : un job qui le porterait couperait Nomad de lui-même |
| caddy (porte publique de Headscale, 19/12) | VPS | les portables Ubuntu, hors du WireGuard, entrent dans le maillage par elle (hs.n4yc0.digital) ; un job Nomad ne peut pas porter l'entrée dans Nomad |
| agent Nomad (nomad.service, tâche planifiée EmpireIA-Nomad) | toutes | Nomad lui-même |
| ansible-pull (empire-gitops*, empire-gitops-tour*, empire-gitops-racine*) | toutes | pose et met à jour l'agent Nomad et ses réglages ; doit marcher quand Nomad est arrêté |

## B. Agents par machine : jobs Nomad `system`, un par machine

| service | lu le 18/12 23:05 ET (part de la capacité) | job cible |
|---|---|---|
| node_exporter (prometheus-node-exporter.service) | VPS 0,39 %, tour 0,53 % | job system node-exporter : image officielle prom/node-exporter tenue par cpu_hard_limit sur la tour et le VPS (Docker), binaire officiel en raw_exec sur portable_linux (sans Docker) |
| Falco (falco-modern-bpf.service) et falcosidekick | VPS 1,37 %, tour 1,75 % | job system falco (docker privilégié, image officielle falcosecurity/falco, cpu_hard_limit) |
| Netdata (netdata.service) | VPS 1,31 %, tour 3,30 % | job system netdata (image officielle netdata/netdata, cpu_hard_limit) sur chaque machine où Netdata est un enfant (meta.netdata, VPS) ; le parent suit avec sa propre config |
| osquery (osqueryd.service) | tour 0,01 % | job system osquery |
| atop, atopacct | VPS 0,11 %, tour 0,09 % | job system atop |
| AIDE (dailyaidecheck) | VPS | job sysbatch périodique |
| windows_exporter | portable | job system sur le client Windows (raw_exec) |

## C. Hermes : job `service` contraint au VPS

Le cerveau de Hermes reste sur le VPS (FOCUS [F-01]) : contrainte `meta.appareil = vps` et ligne `# vps : cerveau de
Hermes` (test `vps_epargne`).

| service | lu le 18/12 23:05 ET | job cible |
|---|---|---|
| hermes-gateway.service (--user) | VPS 1,78 %, le plus gros du VPS | job service hermes |
| empire-voie-hermes.service | VPS | dans le job hermes |
| porte LiteLLM et son cache Redis (ancien compose de passage_litellm) | VPS | job service porte-litellm (nomad/jobs/porte-litellm.nomad.hcl), contraint au VPS ; ancien compose arrêté par le rôle à la bascule |
| claude-rc.service (--user, VPS) et tmux claude-rc (tour) | VPS 0,15 % | job service claude-rc (nomad/jobs/claude-rc.nomad.hcl), sans machine imposée ; anciens hôtes fermés (Ocyan 19/12 9:35 PM ET « uniquement nomad l'aura ») |

## D. Le reste d'officiel : jobs avec CPU déclaré et vraie limite

Gatus, ntfy, redis, cloudflared (connecteur), mcp-duet (serveur MCP filesystem officiel), ansible-rulebook (eda-gatus),
Prefect server et son exportateur (tour), restic, tunnels autossh, models-dev, onWatch, garde HolmesGPT, Graphiti
(compose), Langfuse. Ceux déjà en cours ailleurs ne sont pas refaits ici : Prometheus et Alertmanager (PR #233),
workers Prefect (PR #236).

## E. Pièces maison : pas migrées, remplacées

eau_mesure.py (#232), eau_cause.py, battements d'ansible-pull (#153), bilan Falco, masque_gitleaks.py, masque de
mcp-duet, mcp-natif-sonde, lot-*-pointer, prefect-worker-claude-tache (#217), porte_proxy.py, nomad-alimentation.sh.
Chacune sort dans le lot de son remplaçant officiel (docs/PLAN_MISE_EN_SERVICE.md section 6, issue #19).

## Ce que Nomad limite vraiment (doc officielle lue le 19/12, v2.1.x)

- `resources.cpu` est une garantie et un poids, pas un plafond : « Nomad ensures a task has access to at least as much
  of its allocated CPU bandwidth », et « if a node has idle CPU capacity, a task may use additional CPU resources »
  (sous cgroups v2, converti en `cpu.weight`). Source : developer.hashicorp.com/nomad/docs/architecture/cpu.
- `reserved` du client retire de la place au placement (`cpu.usablecompute`) ; la doc ne dit rien d'un plafond au
  moment de l'exécution.
- `cpu_hard_limit` (« Use hard CPU limiting instead of soft limiting ») existe pour le pilote **docker** seulement.
  Source : developer.hashicorp.com/nomad/docs/job-declare/task-driver/docker.
- **raw_exec** tourne « without any isolation » : aucune limite de CPU. **exec** limite seulement par parts de CPU.
  Sources : pages raw_exec et exec de la même doc. Conséquence : l'autoscaler et le worker Prefect (raw_exec), et
  Prometheus et Alertmanager s'ils passent en raw_exec (#233), ne sont plafonnés par rien. Remède dans le lot D :
  pilote docker et image officielle avec `cpu_hard_limit = true` partout où elle existe ; sinon `cgroup_v2_override`
  de raw_exec vers une tranche systemd plafonnée (`CPUQuota=`), avec l'avertissement de la doc (« May conflict with
  other Nomad driver's cgroups ») inscrit dans docs/erreurs_connues/nomad.md avant usage.
- `nomad.slice` n'est pas une tranche systemd : c'est un dossier de cgroup créé par Nomad (mainteneur tgross,
  hashicorp/nomad#18211). Une ligne `CPUQuota=` posée sur `nomad.slice` par systemd n'est donc pas un plafond prouvé.
- L'autoscaler change le nombre de copies d'un job selon une mesure ; il ne plafonne pas une machine. Ses politiques
  lisent `machine:cpu_travail:pourcent` par l'APM Prometheus (PR #235) et retirent des copies au-dessus du plafond.

## Le risque d'un seul serveur Nomad (tour)

Nomad recommande 3 ou 5 serveurs par région ; avec un seul serveur, la tolérance de panne est 0 (HashiCorp, « Building
Resilient Infrastructure with Nomad: Fault Tolerance and Outage Recovery »). Ce qui tourne déjà continue : « workloads
will continue to run while the Nomad servers are without quorum ». Ce qui s'arrête : tout placement, toute relance
d'une tâche morte sur une autre machine, l'autoscaler, les jobs périodiques. Avec tout dans Nomad, une tour éteinte
fige donc le système au lieu de le déplacer. La voie officielle est 3 serveurs : tour, VPS (serveur léger, à mesurer
contre son plafond de 30 %) et le client Linux WSL2 du portable (#237) ; le portable sur batterie ne casse pas le
quorum de 2 sur 3.

Décision d'Ocyan 19/12 04:39Z : « Oui, ajoute un serveur nomade par appareil. » C'est un seul Nomad : les 3 serveurs
forment un seul cluster (un seul Raft), élisent un chef qui écrit et copient chaque écriture sur au moins 2 serveurs
(doc Consensus Protocol). Les clients connaissent les 3 serveurs (nomad_serveurs_adresses). Quand le portable dort :
2 serveurs sur 3 restent, le quorum tient ; si la tour ou le VPS tombe en même temps, plus de placement jusqu'au retour
d'un des deux, les tâches en cours continuent. Le VPS et le portable entrent dans le même commit (jamais 2 serveurs),
quand le client Linux WSL2 du portable existe (#237). Avant ce commit : latence du maillage VPS-tour lue (Nomad demande
moins de 10 ms entre serveurs) pour régler raft_multiplier, et part du serveur sur le CPU du VPS mesurée après.
Pannes connues S1 à S8 : docs/erreurs_connues/nomad.md.

Activation (19/12, après le report refusé par Ocyan à 16:01Z, « c'est inacceptable ») : la tour, le VPS et Ubuntu WSL2
du portable sont dans nomad_serveurs, dans le même commit. La doc attend moins de 10 ms entre serveurs sans en faire une
obligation ; mesuré le 19/12 15:40Z, tour-VPS 26,8 ms en médiane et 35,4 ms au 99e centile, la distance réseau réelle
entre la maison et le centre de données d'Hostinger (chemin direct, aucun relais). La réponse officielle est
raft_multiplier, posé à 5 (PR 554). Règles Hyper-V de Raft et de Serf relevées posées sur le portable le 19/12 16:56Z
(etat/portable_wsl_etat.txt). Coût : l'agent de la tour, chef du cluster avec 28 jobs, prend 0,6 % d'un cœur en moyenne
(etat/eau_top_tour.txt, 19/12 10:12 ET). Preuve : « nomad server members » à 3 serveurs vivants dans
etat/nomad_lecture.txt, alerte NomadSansTolerance éteinte.

## Ordre

1. Garde CI (cette PR) : socle et maison seulement hors Nomad, reclassés listés.
2. Alerte en direct : `ServiceHorsNomad` (roles/verite, test promtool outils/tests_prometheus/service_hors_nomad.yml) :
   une unité systemd du système (service ou minuterie) active depuis 30 min, absente la veille, hors du socle, sur une
   machine mesurée depuis au moins un jour ; ticket vers ntfy. Lue par le collecteur systemd officiel de node_exporter
   (job Nomad node-exporter). Limite lue dans la doc : ce collecteur ne voit pas les unités --user (Hermes, les pièces
   maison du VPS) ; il faudrait un lecteur des cgroups (cAdvisor, google/cadvisor), à décider par Ocyan.
3. Lot B, un job system à la fois prouvé (node-exporter d'abord : Prometheus doit le lire sur chaque machine).
4. Lot C, Hermes, avec la session hermes (#22).
5. Lot D, avec la vraie limite (docker + cpu_hard_limit) et les politiques de l'autoscaler.
