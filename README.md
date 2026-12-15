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

## Accès au dépôt

Le VPS lit ce dépôt avec une **clé de déploiement en lecture seule** (deploy key), `~/.ssh/empire_ia_gitops_deploy`, via l'alias SSH `github-empire-gitops`.
La tour n'a besoin d'aucun accès GitHub : le VPS la gère par SSH (alias `tour`).

## Prochaines étapes (pas encore déclarées)

- Le portable dans l'inventaire.
- Les autres unités systemd du VPS (une fois listées depuis le VPS).
- Le reste de `config.yaml` de Hermes (`fallback_providers`, `auxiliary`) quand son format exact sera lu.
