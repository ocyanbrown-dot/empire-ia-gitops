# Audit des noms officiels, modules officiels et réalisations (15/12/2026, 21:30 UTC)

Source : ce dépôt (github.com/ocyanbrown-dot/empire-ia-gitops) + sorties réelles du VPS lues dans ~/empire-ia/etat/.
Étoiles GitHub relevées le 15/12/2026.

| # | Ce que tu décris | Nom officiel | Module officiel (dépôt, étoiles) | État réel |
|---|---|---|---|---|
| 1 | Le système décrit dans des fichiers, pas fait à la main | Infrastructure as Code (IaC) | Ansible (ansible/ansible, 71 745) | Fait : dépôt privé, site.yml, ansible-lint profil production OK |
| 2 | Le VPS se remet tout seul à l'état du dépôt | GitOps, modèle pull | ansible-pull (inclus dans Ansible) + minuterie systemd | Vérifié : --check code 0. Minuterie pas installée (mode appliquer, sur ton oui) |
| 3 | Savoir ce qui a été changé à la main | Détection de dérive (configuration drift) | ansible --check --diff + git status (rôle derive) | Fait : empire-ia 0, systemd 0, tour 0, .hermes 1 (jobs.json, corrigé par l'étape 4) |
| 4 | Chaque changement gardé avec sa raison | Piste d'audit (audit trail) | Git (commits « Hermes » avec raison) + etckeeper pour /etc (paquet Ubuntu) | Git fait. etckeeper : rôle prêt, pas lancé (tâches root) |
| 5 | Ne garder que la config, pas l'état qui bouge | Séparation configuration / état | .gitignore + git rm --cached ; filtre clean de Git (gitattributes) + jq (jqlang/jq, 36 600) | Fait pour empire-ia et .hermes (passe 3). jobs.json : étape 4 |
| 6 | Aucun secret dans Git | Détection de secrets | gitleaks (gitleaks/gitleaks, 31 837) | Fait : no leaks à chaque commit |
| 7 | Les décisions écrites | Architecture Decision Records (ADR) | adr-tools (npryce/adr-tools, 5 806) | Fait : ADR 0004 |
| 8 | Tous les appareils reliés entre eux | Réseau maillé (mesh VPN) | Headscale (juanfont/headscale, 46 906) + Tailscale (tailscale/tailscale, 40 843) via artis3n.tailscale (152) | EN SERVICE (corrigé 21:30) : Headscale 0.29.8, contrôle 10.77.0.1:8080 ; VPS 100.64.0.1, tour 100.64.0.2, portable 100.64.0.3 ; WireGuard 10.77.0.x en secours. Pas encore décrit dans le dépôt (plays désactivés jusqu'à réalignement) |
| 9 | Le travail se répartit seul sur les appareils | Orchestrateur de cluster | Nomad (hashicorp/nomad, 17 170) | Prêt dans le dépôt (pools default et portable), pas déployé |
| 10 | Le portable calcule seulement branché | Contrainte d'alimentation (ConditionACPower, tâche Windows « sur secteur ») | ansible.windows (302) + community.windows (240) | Prêt, attend OpenSSH sur Windows et la version de Nomad |
| 11 | Savoir quel module est en service | Contrôle de santé, catalogue de services | Gatus (TwiN/gatus, 13 144), déjà en service | 155 sondes vertes sur 163 ; modules sans sonde pas encore comptés |
| 13 | Messages entre les appareils | Bus de messages | NATS nats-server 2.15.3 (nats-io/nats-server) | EN SERVICE sur 100.64.0.1:4222 (sonde l37), pas encore décrit dans le dépôt |
| 12 | Les tâches lourdes ailleurs que sur le VPS | Orchestration de flux | Prefect (PrefectHQ/prefect, 24 332) | Worker tour en service ; sonde l03 rouge |

## Écarts assumés (pas de module officiel qui existe)
- Headscale : aucun rôle Ansible officiel. On installe le paquet .deb officiel publié par juanfont/headscale avec ansible.builtin.
- Nomad : le rôle communautaire ansible-community/ansible-nomad (316) n'est plus maintenu depuis 08/2024. On installe depuis le dépôt apt officiel de HashiCorp avec ansible.builtin.

## Trouvé pendant l'audit
- ansible-core 2.16.3 (paquet Ubuntu) est trop vieux pour artis3n.tailscale 1.2.1 (exige 2.18). À régler avant que le dépôt gère les clients Tailscale.
- Correction 21:30 : le maillage Headscale tourne déjà (session sœur, etat/maillage.json). L'audit de 21:25 le disait « pas déployé » : faux.
- Registre complet de la conversation (97 modules) : /mnt/project-files/audit-modules/registre_conversation_15-12.md, à fusionner dans registre_modules.md.
- Anciennes collections du paquet Ubuntu (ansible.windows 2.2.0, community.windows 2.1.0) à côté des versions figées (3.3.0, 3.1.0) : Ansible prend les versions figées de ~/.ansible en premier.
