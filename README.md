# empire-ia-gitops

Ce dépôt décrit comment le VPS (srv1928513) et la tour (empire-ia-tour) doivent être.
Une machine ne se modifie plus à la main par SSH : on modifie ce dépôt, et les machines se mettent à jour toutes seules.

## Les mots officiels de ce qu'on fait

| Ce que tu dis | Le nom officiel |
|---|---|
| « on bricole en SSH et ça recommence » | **ClickOps** qui cause de la **dérive de configuration** (configuration drift) |
| « le système doit être conscient de tout ce qu'on lui fait » | **Infrastructure as Code** (IaC) + **source unique de vérité** (single source of truth) |
| « ça doit tenir et se réparer tout seul » | **GitOps** avec **réconciliation en mode pull** (pull-based reconciliation) |
| « chaque changement avec sa raison » | **piste d'audit** (audit trail) : chaque commit Git dit quoi et pourquoi |
| « vérifier sans rien casser » | **dry run** : `ansible-playbook --check --diff` |
| « qu'il refasse la même chose sans dégât » | **idempotence** : relancer 100 fois donne le même résultat |

## Les modules officiels utilisés (et pourquoi)

| Module | Projet officiel | Pourquoi |
|---|---|---|
| `ansible-pull` | [ansible/ansible](https://github.com/ansible/ansible) | Chaque 30 min, le VPS tire ce dépôt et applique `site.yml`. C'est la machine qui vient chercher la vérité, personne ne pousse à la main. |
| `ansible.builtin.systemd_service` | ansible/ansible | Déclare les services (tunnel, worker Prefect, minuterie) : actifs, lancés au démarrage. |
| `ansible.builtin.template` | ansible/ansible | Écrit les fichiers `.service` depuis le dépôt. Si quelqu'un les change à la main, le prochain passage les remet. |
| `ansible.builtin.slurp` + filtre `combine` | ansible/ansible | Lit `~/.hermes/config.yaml` et change SEULEMENT la section `model`. Les clés API ne quittent jamais le VPS. |
| `ansible.builtin.copy` (`backup: true`) | ansible/ansible | Garde une copie datée de l'ancien fichier avant chaque changement. |
| `ansible.builtin.apt` | ansible/ansible | Installe etckeeper. |
| [etckeeper](https://etckeeper.branchable.com/) | paquet Ubuntu officiel | Met `/etc` sous Git : chaque changement système (apt, sudo) laisse une trace. |
| `ansible-lint` | [ansible/ansible-lint](https://github.com/ansible/ansible-lint) | Vérifie le dépôt. Il passe au niveau « production ». |

## Ce que le dépôt déclare

| Rôle | Machine | Ce qu'il garantit |
|---|---|---|
| `hermes_config` | VPS | Le cerveau de Hermes. `modele_actif: glm` aujourd'hui. **Jeudi : changer en `claude` dans `host_vars/vps.yml`, commit, fini.** |
| `tunnels_autossh` | VPS | Le tunnel `prefect-tunnel-tour` (autossh, port 4200 vers la tour), toujours relancé. Ajouter un tunnel = ajouter 4 lignes dans `host_vars/vps.yml`. |
| `prefect_worker` | tour | Prefect 3.9.8, le worker `tour-1` sur le pool `tour`, linger actif. |
| `ansible_pull` | VPS | La minuterie `empire-gitops.timer` (toutes les 30 min, Nice 19, 20 % de CPU max, pour ne pas étouffer le VPS bridé). |
| `derive` | les deux | Signale tout fichier changé à la main et pas commité dans `~/.hermes`, `~/.config/systemd/user`, `~/empire-ia`. |
| `etckeeper` | les deux | `/etc` sous Git. Demande sudo, donc lancé une seule fois à la main (tag `root`), jamais par la minuterie. |

## Les deux modes

- `gitops_mode: verifier` (actuel) : la minuterie lance `--check --diff`. Elle montre les écarts dans `~/empire-ia/etat/ansible-pull.log` et ne touche à rien.
- `gitops_mode: appliquer` : elle corrige les écarts toute seule. On passe à ce mode seulement après avoir lu un `--check` propre et sur le oui d'Ocyan.

## La règle qui empêche la rechute

1. Plus de changement à la main sur les machines. Si c'est urgent et fait à la main, on l'ajoute ici le jour même.
2. Chaque commit dit **quoi** et **pourquoi** (voir `CHANGEMENTS.md`).
3. Aucun secret ici. Les clés restent sur les machines (`.gitignore` les bloque).

## Le système réparti sur tous les appareils

**Le nom officiel :** un **orchestrateur de grappe** (cluster orchestrator) avec **découverte automatique des nœuds**. Les machines forment une seule réserve de calcul (resource pooling), et l'ordonnanceur (scheduler) place le travail tout seul là où il y a de la place.

| Pièce | Projet officiel | Rôle |
|---|---|---|
| Nomad | [hashicorp/nomad](https://github.com/hashicorp/nomad) | L'ordonnanceur. Un appareil qui lance le client Nomad s'inscrit tout seul, et le serveur lui donne du travail sans qu'on le dise. Serveur sur la tour (4 cœurs), pas sur le VPS bridé. |
| Job Nomad de type `system` | hashicorp/nomad | `nomad/brouillons/prefect-worker.nomad.hcl` (en attente) : un worker Prefect sur CHAQUE appareil de classe `calcul`, y compris ceux qui arrivent plus tard. |
| Node pool `portable` | hashicorp/nomad | Le portable a son propre groupe, avec un job à priorité basse (20). |
| Headscale | [juanfont/headscale](https://github.com/juanfont/headscale) | Serveur du réseau privé entre tous les appareils, où qu'ils soient. Version 0.29.8, paquet officiel déjà téléchargé sur le VPS. |
| Tailscale | [tailscale/tailscale](https://github.com/tailscale/tailscale) | Le client du réseau privé sur chaque appareil (Linux, Windows, iPhone). |

Prefect décide **quoi** lancer, Nomad décide **où**.

| Appareil | Dans le maillage | Calcule |
|---|---|---|
| Tour | oui | oui, classe `calcul`, serveur Nomad |
| VPS | oui (héberge Headscale) | non, classe `leger` : il garde son CPU |
| Portable | oui | oui, pool `portable`, priorité basse, **seulement branché sur le secteur** (tâche planifiée Windows « arrêter si passage sur batterie ») |
| iPhone | oui (appli Tailscale, serveur `https://headscale.n4yc0.digital`) | non : iOS ne peut pas faire tourner un agent Nomad |
| Nouvel appareil Linux | installer Tailscale (script officiel), l'ajouter dans `inventory/hosts.yml`, un commit (rôle artis3n.tailscale.machine fait le reste) | oui, tout seul dès son inscription |

**A faire avant de lancer :**
- Un enregistrement DNS `headscale.n4yc0.digital` vers l'IP du VPS, en DNS seulement (nuage gris). Headscale ne fonctionne pas derrière le tunnel Cloudflare.
- Le port 443 du VPS ouvert pour Headscale.
- Prefect doit écouter sur le maillage (aujourd'hui seulement en 127.0.0.1 sur le VPS).

## Accès au dépôt

Le VPS lit ce dépôt avec une **clé de déploiement en lecture seule** (deploy key), `~/.ssh/empire_ia_gitops_deploy`, via l'alias SSH `github-empire-gitops`.
La tour n'a besoin d'aucun accès GitHub : le VPS la gère par SSH (alias `tour`).

## Prochaines étapes (pas encore déclarées)

- Les autres unités systemd du VPS (une fois listées depuis le VPS).
- Le reste de `config.yaml` de Hermes (`fallback_providers`, `auxiliary`) quand son format exact sera lu.

## Seulement des modules officiels (audit du 15/12)

| Besoin | Module officiel | Dépôt | Remplace |
|---|---|---|---|
| Tout décrire et appliquer | Ansible (ansible.builtin) | github.com/ansible/ansible | les commandes tapées à la main |
| Client du maillage Linux | rôle artis3n.tailscale.machine | github.com/artis3n/ansible-collection-tailscale | notre rôle tailscale_client et amorcage/nouvel_appareil.sh |
| Portable Windows | ansible.windows + community.windows (win_package, win_get_url, win_unzip, win_template, win_scheduled_task) | github.com/ansible-collections/ansible.windows, github.com/ansible-collections/community.windows | amorcage/portable_windows.ps1 |
| Secteur seulement (portable) | ConditionACPower de systemd, règles udev, options batterie du Planificateur de tâches Windows | systemd, Windows | le script maison |
| Serveur du maillage | paquet officiel Headscale | github.com/juanfont/headscale | rien (aucun rôle Ansible officiel n'existe) |
| Répartition du travail | dépôt apt officiel HashiCorp + config HCL native | github.com/hashicorp/nomad | rien (le rôle communautaire ansible-community/ansible-nomad n'est plus mis à jour depuis août 2024) |
| Secrets avant chaque commit | gitleaks | github.com/gitleaks/gitleaks | rien |

Les fichiers amorcage/bloc_*.txt ne sont pas du système : ce sont les commandes officielles (git, ansible-pull, ansible-galaxy, gitleaks) collées une seule fois pour démarrer.

Nouvel appareil Linux : installer Tailscale avec son script officiel (tailscale.com/install.sh), l'ajouter dans inventory/hosts.yml (groupes maillage et nomad_clients), un commit. Ansible fait le reste.
