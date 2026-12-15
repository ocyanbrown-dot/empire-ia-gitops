# Registre des modules d'Empire IA (tous ceux jamais discutés)

Source de vérité : ce fichier dans le dépôt empire-ia-gitops (docs/REGISTRE_MODULES.md), copié sur le VPS dans ~/empire-ia/etat/registre_modules.md.
Règle d'Ocyan (15/12 21:02 et 22:00) : chaque module discuté est ici pour toujours, même retiré ou rejeté, avec la date de la décision. Le nombre de modules « pas en service » doit tomber à 0.
Mis à jour le 15/12 22:58 UTC. Les lignes « MAISON À REMPLACER » et « NON INSCRIT » sont ajoutées seules par le générateur, à partir de l'inventaire du VPS (docs/inventaire/vps.txt). Base : audit du 15/12 21:20 (97 lignes) + décisions de 21:21 à 22:40 + composants maison du squelette + plugins de Hermes.

## Compte
- Total : 228 modules
- EN SERVICE : 51
- DÉCIDÉ : 32
- MAISON À REMPLACER : 28
- NON DISCUTÉ : 22
- PROPOSÉ : 21
- NON MESURÉ : 21
- REJETÉ : 18
- ROUGE : 14
- À L'ÉTUDE : 8
- PAUSE : 4
- RETIRÉ : 3
- RETRAIT EN COURS : 3
- EN COURS : 2
- À PROUVER : 1
- **Pas encore en service (à ramener à 0) : 127** (MAISON À REMPLACER, NON INSCRIT, ROUGE, RETRAIT EN COURS, DÉCIDÉ, À PROUVER, NON DISCUTÉ, NON MESURÉ, PAUSE, EN COURS). RETIRÉ, REJETÉ, PROPOSÉ et À L'ÉTUDE ne comptent pas : ce sont des décisions.
- Mesure en direct : Gatus, 148 sondes vertes sur 158 à 22:04 UTC. Prochaine étape : une sonde fonctionnelle par ligne, et ce compte sortira de Gatus, pas d'une main.

## Ce que veut dire « en service »
Un module est en service quand sa sonde fonctionnelle Gatus vérifie qu'il fait son vrai travail (une vraie réponse, un vrai résultat), pas seulement que son processus tourne (vivant) ou qu'il est installé.
Il est gardé en service par trois verrous : Ansible en mode appliquer (état voulu started + enabled), systemd Restart=on-failure (relance seule), Gatus (alerte quand le résultat manque).

## Options éteintes sans raison (audit de configuration, règle d'Ocyan du 15/12 22:50)
Chaque option d'un module doit être allumée, ou éteinte avec une raison écrite (ligne dans CHANGEMENTS.md ou un ADR). Une option éteinte sans raison écrite compte comme un défaut.
Méthode, en mode vérifier seulement : CUE (cue-lang/cue) compare le schéma complet des options d'un module à notre config ; Conftest refuse une option éteinte sans raison ; OpenFeature + flagd pour les interrupteurs de notre propre code ; une sonde Gatus par fonction importante. Ordre : LiteLLM ou agentgateway, Hermes, Honcho, Prefect, Gatus.

## Modules
| # | Module officiel | Dépôt officiel | Rôle | Hôte | Statut | Dernière décision (UTC 15/12) | Options éteintes sans raison |
|---|---|---|---|---|---|---|---|
| 1 | Hermes Agent | NousResearch/hermes-agent (plus de 200 000 étoiles, cité 19:07) | agent qui pilote tout | VPS | EN SERVICE (sur GLM, 0 ligne Claude dans config.yaml) | 19:28 | plugins qqbot et weixin allumés sans usage connu ; empire-parler éteint sans raison écrite ; le reste à mesurer |
| 2 | Mémoire native Hermes (MEMORY.md, USER.md, session_search) | NousResearch/hermes-agent | mémoire entre sessions | VPS | EN SERVICE (ligne du 15/12, 2 548 caractères) | 20:23 | à mesurer |
| 3 | Honcho | plastic-labs/honcho | mémoire long terme de Hermes | VPS 10.77.0.5:8000 | EN SERVICE (HTTP 200) | 20:23 | à mesurer |
| 4 | adr-tools | npryce/adr-tools | registre des décisions (ADR 0001 à 0004) | VPS | EN SERVICE | 20:23 | à mesurer |
| 5 | Claude Code + Remote Control (claude-rc.service, tmux, linger) | anthropics/claude-code | pont de Claude vers le VPS | VPS | EN SERVICE | 01:15 | à mesurer |
| 6 | Serveur MCP filesystem « Cloudfare MPC » (mcp-duet, fastmcp) | modelcontextprotocol/servers | lecture seule du VPS pour Claude | VPS 127.0.0.1:8765 | ROUGE (sonde mcp-natif sans battement depuis 2 h ; certaines lectures renvoient 500) | 21:15 lu | à mesurer |
| 7 | Cloudflare Tunnel + Access (Managed OAuth, One-time PIN, WAF) | cloudflare/cloudflared | expose le connecteur sous cadenas | VPS | EN SERVICE | 05:33 | à mesurer |
| 8 | Terraform + fournisseur Cloudflare | hashicorp/terraform, cloudflare/terraform-provider-cloudflare | Cloudflare en code (12 ressources importées) | VPS | EN SERVICE | 05:59 | à mesurer |
| 9 | gitleaks | gitleaks/gitleaks | bloque les secrets avant commit | VPS | EN SERVICE (aucune fuite trouvée) | 20:42 | à mesurer |
| 10 | Git + .gitignore (séparation configuration / état) | git | piste d'audit | VPS, tour | EN SERVICE (dérive empire-ia 0 après passe 3) | 21:10 | à mesurer |
| 11 | Ansible + ansible-pull en mode vérifier | ansible/ansible (★71 745) | GitOps, source unique de vérité | VPS (gère la tour par SSH) | EN SERVICE (--check code 0) | 21:01 | à mesurer |
| 12 | ansible-lint | ansible/ansible-lint | contrôle du dépôt | dépôt | EN SERVICE (niveau production) | 20:13 | à mesurer |
| 13 | Dépôt privé empire-ia-gitops | ocyanbrown-dot/empire-ia-gitops | état voulu des machines | GitHub | EN SERVICE (clé de déploiement en lecture seule) | 20:33 | à mesurer |
| 14 | Collection artis3n.tailscale 1.2.1 (rôle machine) | artis3n/ansible-collection-tailscale (★152 ; ancien rôle archivé ★484) | client du maillage en code | VPS (installée) | DÉCIDÉ (installée, rien appliqué) | 21:01 | à mesurer |
| 15 | Collections ansible.windows 3.3.0 + community.windows 3.1.0 | ansible-collections/ansible.windows (★302), ansible-collections/community.windows (★240) | portable Windows en code (win_scheduled_task sur secteur) | VPS (installées) | DÉCIDÉ (installées, rien appliqué) | 21:01 | à mesurer |
| 16 | Minuterie empire-gitops.timer (ansible-pull toutes les 30 min, mode appliquer) | ansible/ansible | réparation automatique de la dérive | VPS | EN COURS 23:12 : oui d'Ocyan « mode appliquer sur le VPS et la tour » ; le lot 1 fait un contrôle à blanc puis applique, sans les plays sudo (tag root) ; preuve etat/lot1_gitops.txt | 23:12 | à mesurer |
| 17 | etckeeper | paquet Ubuntu | /etc sous Git | VPS, tour | DÉCIDÉ (rôle non appliqué ; derive.yml lit déjà /etc, à vérifier) | 20:03 | à mesurer |
| 18 | Minuteries gitops-horaire.timer + derive-check.timer | maison autour de git et Ansible | commit horaire et détection de dérive | VPS | EN SERVICE (listées dans diag_charge) | 20:03 | à mesurer |
| 19 | Prefect serveur 3.9.8 | PrefectHQ/prefect | décide quoi lancer | VPS 127.0.0.1:4200 | ROUGE (sonde l03-flow-prefect rouge) | 21:15 lu | à mesurer |
| 20 | Prefect worker tour-1, pool « tour » | PrefectHQ/prefect | calcul sur la tour (control plane / data plane) | tour | EN SERVICE (READY), aucun job lourd déporté encore | 19:58 | à mesurer |
| 21 | autossh prefect-tunnel-tour | paquet Ubuntu autossh | Prefect du VPS visible sur la tour | VPS vers tour | EN SERVICE (HTTP 200) ; à remplacer par le maillage | 19:55 | à mesurer |
| 22 | uv | astral-sh/uv | installe Prefect sur la tour | tour | EN SERVICE | 19:58 | à mesurer |
| 23 | LiteLLM proxy (port 5798, service litellm-glm) | BerriAI/litellm | passage obligé vers GLM | VPS | ROUGE (connexion refusée depuis le redémarrage de l'étape 6, 22:00 ; ancienne config remise) | 22:04 | fallbacks éteints avec raison écrite (règle d'Ocyan : aucun repli) ; le reste à mesurer |
| 24 | GLM glm-5-3-flash-uncensored, fournisseur ghost | fournisseur Ghost | modèle de relais jusqu'au jeudi 17/12 07:00 ET | nuage | EN SERVICE (HTTP 200) | 19:28 | à mesurer |
| 25 | Bascule GLM (bascule_glm.py, bascule-glm.timer, passation) | maison | tout sur GLM, retour seul sous 80 % | VPS | EN SERVICE (ACTIVE niveau 100) | 19:46 | à mesurer |
| 26 | Contrôle de fraîcheur de la jauge quota (data freshness check) | aucun dépôt nommé | rendre la jauge quota vraie | VPS | DÉCIDÉ (pas fait : la jauge dit encore 98 %) | 17:19 | à mesurer |
| 27 | Porte 5799 : liste d'appelants + coupe-circuit | maison | filtre des appels GLM | VPS | EN SERVICE pour la liste ; coupe-circuit DÉCIDÉ | 08:53 | à mesurer |
| 28 | Gatus | TwiN/gatus (★13 144) | contrôle de santé, 163 sondes | VPS 127.0.0.1:8090 | EN SERVICE (154/163 vertes) | 21:11 | à mesurer |
| 29 | Netdata (parent ML + relais d'alarmes) | netdata/netdata | métriques et alarmes | VPS | EN SERVICE (processus vu, sondes de vie) | 01:20 | à mesurer |
| 30 | adnanh/webhook (réconciliateur) | adnanh/webhook | boucle de réconciliation | VPS :9077 | EN SERVICE (sonde de vie) | 01:20 | à mesurer |
| 31 | StackStorm (st2-web) | StackStorm/st2 | runbooks | VPS | EN SERVICE (sonde de vie) | 01:20 | à mesurer |
| 32 | Event-Driven Ansible (ansible-rulebook) | ansible/event-driven-ansible | réactions automatiques | VPS | EN SERVICE (sondes eda) | 01:20 | à mesurer |
| 33 | Keep | keephq/keep | AIOps | inconnu | PROPOSÉ (statut jamais confirmé) | 01:20 | s.o. |
| 34 | Langfuse (web, import, rétention) | langfuse/langfuse | traces et coûts par appel | VPS | EN SERVICE | 19:23 | à mesurer |
| 35 | Évaluateurs Langfuse (6 en ligne) | langfuse/langfuse | juger les sorties | VPS | ROUGE (aucune preuve verte) | 21:02 | à mesurer |
| 36 | MCP Inspector --cli (test de contrat) | modelcontextprotocol/inspector | contrat du connecteur | VPS | ROUGE (preuve attendue, contrat-mcp-duet.timer existe) | 21:02 | à mesurer |
| 37 | Headscale 0.29.8 | juanfont/headscale (★46 906) | serveur du maillage | VPS 10.77.0.1:8080 | EN SERVICE (lu 21:11 ; le plan le croyait absent) | 21:01 | à mesurer |
| 38 | Tailscale (client) | tailscale/tailscale | membre du maillage | VPS, tour, portable, iPhones | EN SERVICE sur VPS, tour, portable ; iPhone perso hors ligne | 20:15 | à mesurer |
| 39 | WireGuard | wireguard | réseau de secours 10.77.0.x | VPS, tour, portable | EN SERVICE | 19:48 | à mesurer |
| 40 | NATS nats-server 2.15.3 | nats-io/nats-server (à confirmer) | bus des gestes (sonde l37) | VPS 100.64.0.1:4222 | NON DISCUTÉ (tourne) | aucun | à mesurer |
| 41 | usbmuxd (iPhone 14, iPhone XR) | libimobiledevice/usbmuxd (à confirmer) | relais des iPhones par USB | tour | NON DISCUTÉ (en ligne) | aucun | à mesurer |
| 42 | HashiCorp Nomad (serveur tour ; clients tour, VPS, portable ; job system prefect-worker) | hashicorp/nomad (★17 170) | décide où lancer chaque travail | tour, VPS, portable | DÉCIDÉ (rôles dans le dépôt, rien installé) | 21:01 | à mesurer |
| 43 | Node pool Nomad « portable » + ConditionACPower / tâche Windows sur secteur | hashicorp/nomad, systemd | portable calcule seulement branché | portable | DÉCIDÉ | 20:15 | à mesurer |
| 44 | Hermes Agent API Server (hermes gateway, port 8642, /api/sessions) + route hermes-api.n4yc0.digital + jeton de service Cloudflare Access | NousResearch/hermes-agent, cloudflare/cloudflared | canal direct Claude vers Hermes | VPS | DÉCIDÉ (section gateway.api_server sans enabled: true) | 20:18 | à mesurer |
| 45 | Contrôle d'admission (admission.py, ouvriers.slice CPUQuota/MemoryHigh) | systemd | refuse le travail quand la charge monte | VPS | EN SERVICE (preuve VERT dans chemin_critique.md) | 17:28 | à mesurer |
| 46 | aide, timer hebdomadaire plafonné (Nice 19, CPUQuota 10 %) | aide (paquet Ubuntu) | intégrité des fichiers | VPS | DÉCIDÉ (bloc 19:42 jamais lancé ; aide part encore chaque jour vers 03:30) | 19:42 | à mesurer |
| 47 | Déport vers la tour (routeur sémantique, Chromium, ffmpeg, Python lourd) | PrefectHQ/prefect | VPS sous 25 % de CPU | tour | DÉCIDÉ (rien déporté) | 20:18 | à mesurer |
| 48 | Registre des modules / catalogue de services (inventory/modules.yml, registre_modules.md) | Gatus + Ansible | compter « pas en service » = 0 | dépôt, VPS | EN COURS (ce fichier, dans le dépôt) | 22:10 | à mesurer |
| 49 | WhatsApp (passerelle Hermes) | NousResearch/hermes-agent | canal manuel Ocyan vers Hermes | VPS | EN SERVICE (sonde de vie) | 07:17 | à mesurer |
| 50 | Playwright | microsoft/playwright | navigateur automatisé | VPS | EN SERVICE (CHAMP_EMAIL_OK) | 05:59 | à mesurer |
| 51 | semantic-router (routeur_semantique.py) | aurelio-labs/semantic-router | tri des demandes | VPS | EN SERVICE (11 % CPU, à déporter) | 18:34 | à mesurer |
| 52 | LiteLLM router par coût + cache redis-semantic | BerriAI/litellm | bon modèle au bon prix | VPS | DÉCIDÉ (statut jamais prouvé) | 08:38 | à mesurer |
| 53 | Semgrep, pre-commit, GitHub Actions avec branche protégée | semgrep/semgrep, pre-commit/pre-commit, GitHub | prévenir les régressions | dépôt | DÉCIDÉ (en file) | 01:36 | à mesurer |
| 54 | Registre CAPA + dérive (R-20261215-025146-6347, preuve_derive_capa.sh) | pratique ISO, pas de dépôt | causes et correctifs | VPS | ROUGE (en file, pas prouvé) | 09:30 | à mesurer |
| 55 | Battements Gatus (dead man's switch) | TwiN/gatus | battements des minuteries | VPS | ROUGE pour 8 battements : heartbeat-ame, l03-flow-prefect, l27-outils-smolagents, mcp-natif, minuteur-branchements-sonde, minuteur-canal-approuver, minuteur-wow-service-client, strangler-executeur | 21:15 lu | à mesurer |
| 56 | LlamaIndex RAG (sonde l01) | run-llama/llama_index (à confirmer) | recherche documentaire | VPS | NON DISCUTÉ (vert) | aucun | à mesurer |
| 57 | Mem0 (sondes l02) | mem0ai/mem0 (à confirmer) | mémoire | VPS :5818 | RETIRÉ (décision Ocyan 21:24 ; 40/40 souvenirs dans Honcho ; sauvegarde ~/sauvegardes/mem0-20261215-1645 ; mem0-memoire.service arrêté) | 21:49 | s.o. |
| 58 | LangGraph (l04) | langchain-ai/langgraph (à confirmer) | DAG d'agents | VPS | NON DISCUTÉ (vert) | aucun | à mesurer |
| 59 | Montage MPT (l05) | inconnu | montage vidéo | VPS | NON DISCUTÉ (vert à 21:15, rouge à 09:31) | 09:31 | à mesurer |
| 60 | promptfoo (l06) | promptfoo/promptfoo (à confirmer) | juge des sorties | VPS | NON DISCUTÉ (vert) | aucun | à mesurer |
| 61 | DSPy (l07, juge_consignes_dspy) | stanfordnlp/dspy (à confirmer) | optimisation des consignes | VPS | NON DISCUTÉ (vert) | aucun | à mesurer |
| 62 | Arize Phoenix (l09) | Arize-ai/phoenix (à confirmer) | traces | VPS | NON DISCUTÉ (vert) | aucun | à mesurer |
| 63 | CrewAI (l10, etat/agents_crewai) | crewAIInc/crewAI (à confirmer) | rôles d'agents | VPS | NON DISCUTÉ (vert) | aucun | à mesurer |
| 64 | Caliper (l21-capacites-caliper) | inconnu | capacités mesurées | VPS | NON DISCUTÉ (vert à 21:15, rouge à 08:53) | 08:53 | à mesurer |
| 65 | OpenHands (l22) | All-Hands-AI/OpenHands (à confirmer) | réparation par agent | VPS | NON DISCUTÉ (vert) | aucun | à mesurer |
| 66 | Ollama « libre abliterate » (l24) | ollama/ollama (à confirmer) | modèle local | à confirmer (tour interdite au LLM) | RETRAIT EN COURS (décision 21:21) : tunnel tour-ollama arrêté ; le conteneur honcho-ollama de la tour tourne encore, il sert les embeddings nomic de Honcho et a chargé qwen | 22:04 | à mesurer |
| 67 | Open Policy Agent (l26, garde-opa) | open-policy-agent/opa (à confirmer) | politique en code | VPS | NON DISCUTÉ (vert) | 19:23 | à mesurer |
| 68 | smolagents (l27) | huggingface/smolagents (à confirmer) | outils d'agents | VPS | ROUGE | 21:15 lu | à mesurer |
| 69 | STORM (l34) + contradicteur (l32) | stanford-oval/storm (à confirmer) | angles de recherche | tour (qwen) puis GLM | NON DISCUTÉ aujourd'hui (vert) | 01:10 | à mesurer |
| 70 | GraphRAG (l35) | microsoft/graphrag (à confirmer) | graphe de connaissances | VPS | NON DISCUTÉ (vert) | aucun | à mesurer |
| 71 | node-exporter (l42) | prometheus/node_exporter (à confirmer) | conscience disque | VPS | NON DISCUTÉ (vert) | aucun | à mesurer |
| 72 | Chrome CDP (l44, bureau.ps1) | Chrome DevTools Protocol | pilote Chrome du portable | portable | NON DISCUTÉ aujourd'hui (vert) | 01:10 | à mesurer |
| 73 | RouteLLM (routellm_signal.json) | lm-sys/RouteLLM (à confirmer) | routage par difficulté | VPS | NON DISCUTÉ (fichier présent, pas de sonde) | aucun | à mesurer |
| 74 | ntfy | binwiederhier/ntfy (à confirmer) | notifications vers Ocyan | VPS | NON DISCUTÉ (vert) | aucun | à mesurer |
| 75 | Open WebUI | open-webui/open-webui | interface de chat | VPS (Docker) | PAUSE (décision d'Ocyan du 8/12) | aucun | à mesurer |
| 76 | 45 minuteries en pause depuis le 9/12 | maison | production et allègement | VPS | PAUSE (rallumer une à une jeudi, sur son oui) | 18:00 | à mesurer |
| 77 | Cron « Perfection des skills » sur Codex | OpenAI Codex | entretien des skills | VPS | PAUSE (quota Codex jusqu'au 24/12 environ) | 18:00 | à mesurer |
| 78 | github/github-mcp-server | github/github-mcp-server | GitHub dans Hermes | VPS | PROPOSÉ | 01:36 | s.o. |
| 79 | mcp-proxy ou supergateway | sparfenyuk/mcp-proxy, supercorp-ai/supergateway | pont stdio vers HTTP | VPS | PROPOSÉ | 04:43 | s.o. |
| 80 | K3s | k3s-io/k3s | orchestrateur de cluster | tous | PROPOSÉ, écarté au profit de Nomad | 20:13 | s.o. |
| 81 | Ray | ray-project/ray | calcul Python réparti | tous | PROPOSÉ (calcul vidéo, pas retenu) | 20:13 | s.o. |
| 82 | exo | exo-explore/exo (★48 400) | cluster d'IA multi-appareils | tour | PROPOSÉ (branché seulement si iOS revient) | 20:16 | s.o. |
| 83 | NixOS | NixOS/nixpkgs | système entièrement déclaré | VPS | PROPOSÉ, pas maintenant | 20:03 | s.o. |
| 84 | Uptime Kuma | louislam/uptime-kuma (★95 600, notes de la tâche) | contrôle de santé | VPS | REJETÉ (Gatus existe déjà) | 21:10 | s.o. |
| 85 | ansible-community/ansible-nomad | ansible-community/ansible-nomad (★316) | rôle Nomad communautaire | dépôt | REJETÉ (plus mis à jour depuis août 2024) | 21:01 | s.o. |
| 86 | Plugin mcp-serve | NousResearch/hermes-official-plugins | messagerie Hermes | VPS | REJETÉ (pas une session de travail, stdio) | 19:07 | s.o. |
| 87 | Temporal | temporalio/temporal | orchestration durable | VPS | REJETÉ (référence, Prefect retenu) | 08:53 | s.o. |
| 88 | Mem0, Hindsight, OpenRouter, Portkey | mem0ai/mem0, OpenRouter, Portkey-AI/gateway | mémoire et passerelles LLM | aucun | Mem0 RETIRÉ (21:24) ; Hindsight, OpenRouter, Portkey REJETÉS « pour l'instant » | 21:24 | s.o. |
| 89 | Boîte d'entrée maison boite_claude_duet / reponses/ / envoyer_a_hermes / systemd path unit | maison | canal Claude vers Hermes | VPS | REJETÉ (Ocyan 19:06 « rien de homemade », annulé 19:11, remplacé par l'API Server) | 19:32 | s.o. |
| 90 | Scripts nouvel_appareil.sh, portable_windows.ps1, rôle tailscale_client maison | maison | démarrage d'appareil | dépôt | REJETÉ (remplacés par artis3n.tailscale et ansible.windows, commit 6feb9c8) | 21:01 | s.o. |
| 91 | Tailscale Funnel, trycloudflare | tailscale/tailscale, cloudflare/cloudflared | exposition publique | VPS | REJETÉ par Claude (pas de cadenas) | 05:59 | s.o. |
| 92 | Gemini gratuit (GEMINI_API_KEY) | Google | relais de quota | nuage | RETRAIT EN COURS : étape 7c repointe le nom gratuit-gemini vers GLM, Gemini sort de LiteLLM | 22:40 | à mesurer |
| 93 | Jeton Claude dans GitHub (anthropics/claude-code-action) | anthropics/claude-code-action | Claude dans GitHub Actions | GitHub | REJETÉ pour l'instant | 08:09 | s.o. |
| 94 | Jeton Cloudflare à privilèges minimaux | Cloudflare | sécurité | Cloudflare | REJETÉ par Ocyan (« ça me convient tkt ») | 05:34 | s.o. |
| 95 | skipDangerousModePermissionPrompt | anthropics/claude-code | réglage Claude Code | VPS | REJETÉ par Ocyan (ne pas l'ajouter) | 01:15 | s.o. |
| 96 | LLM sur la tour (Ollama / qwen 3B) | ollama/ollama | modèle local | tour | RETRAIT EN COURS : 4 programmes appellent encore qwen (routeur_modeles, crochet_fond, contradicteur, banc_refus) ; étape 7 les passe sur GLM | 22:04 | à mesurer |
| 97 | Relais aveugle de toute idée vers GLM | aucun | contourner un refus | VPS | REJETÉ par Claude (sécurité) | 02:25 | s.o. |
| 98 | Renovate (application GitHub Mend Renovate) | renovatebot/renovate (★23 518) | met à jour toutes les versions figées du dépôt par pull request | GitHub | DÉCIDÉ (attend ton clic OAuth sur l'application) | 21:28 | à mesurer |
| 99 | unattended-upgrades | paquet Debian/Ubuntu (★369 sur le miroir GitHub) | correctifs de sécurité du système | VPS, tour | DÉCIDÉ | 21:28 | à mesurer |
| 100 | ansible-core 2.21.7 (venv officiel pip) | ansible/ansible (★71 745) | moteur du GitOps | VPS | EN SERVICE (contrôle à blanc code 0) | 22:00 | à mesurer |
| 101 | Collection community.general 12.6.8 (git_config) | ansible-collections/community.general | filtre Git de Hermes en module officiel | VPS | EN SERVICE (installée) | 22:00 | à mesurer |
| 102 | Rôle modules_retires (arrêt et désactivation déclarés) | ansible/ansible | garde éteint ce qui est retiré | VPS, tour | DÉCIDÉ (dans le dépôt, mode vérifier) | 21:40 | à mesurer |
| 103 | Cache exact LiteLLM (Redis, conteneur redis-cache) | BerriAI/litellm (★65 091), redis | 2e appel identique = 0 appel au modèle | VPS 127.0.0.1:6379 | EN SERVICE pour 3 classes seulement (traduction, classement, vérification) | 22:00 | à mesurer |
| 104 | Détection des appels répétés dans Langfuse | langfuse/langfuse (★38 655) | repérer tout appel vu 2 fois | VPS | DÉCIDÉ | 22:10 | à mesurer |
| 105 | Skills natives de Hermes (SKILL.md, revue tous les 10 tours) | NousResearch/hermes-agent (★272 949) | un travail répété devient une skill avec ses scripts | VPS | À PROUVER (fonction documentée, usage chez toi pas mesuré) | 22:10 | à mesurer |
| 106 | Cache des tâches Prefect (cache_policy) + flows en DAG | PrefectHQ/prefect (★24 332) | le squelette tourne en DAG, même entrée = pas recalculé | VPS, tour | DÉCIDÉ | 22:10 | à mesurer |
| 107 | Compilateurs de traces en code (etchplan, determinize, autocompile) | Egoist-Machines/etchplan (★32), iamdgarcia/determinize (★0), mirkokiefer/autocompile (★6) | appel répété transformé en code tout seul | aucun | REJETÉ (pas officiels, trop petits) | 22:10 | s.o. |
| 108 | Sondes fonctionnelles Gatus (conditions sur le corps de la réponse) | TwiN/gatus (★13 144) | « en service » = fait son travail, pas juste vivant | VPS | DÉCIDÉ (une par module du registre) | 22:10 | à mesurer |
| 109 | systemd Restart=on-failure (self-healing) | systemd | relance seule un module qui tombe | VPS, tour | DÉCIDÉ (fichier d'appoint par module, mode appliquer) | 22:10 | à mesurer |
| 110 | Backstage, catalogue de logiciels | backstage/backstage (★35 055) | unit tous les modules (API, MCP, GraphQL, gRPC, AsyncAPI) dans un catalogue | tour | DÉCIDÉ (après Nomad) | 22:10 | à mesurer |
| 111 | Consul, registre de services + contrôles de santé | hashicorp/consul (★30 154) | chaque service vivant s'inscrit et se fait vérifier | tous | REJETÉ 22:11 (la découverte native de Nomad, avec contrôles de santé, suffit pour 3 machines ; seulement si un maillage de services devient nécessaire) | 22:15 | s.o. |
| 112 | osquery, découverte sur chaque machine | osquery/osquery (★23 879) | déniche processus, ports, unités, conteneurs, paquets, crontab | VPS, tour, portable | DÉCIDÉ | 22:10 | à mesurer |
| 113 | Syft, inventaire des bibliothèques (SBOM) | anchore/syft (★10 068) | déniche chaque SDK et bibliothèque | aucun | REJETÉ 22:15 (Trivy fait la même chose et vérifie aussi les failles) | 22:15 | s.o. |
| 114 | Trivy, inventaire des bibliothèques (SBOM) + failles connues | aquasecurity/trivy (★40 269) | déniche chaque SDK et bibliothèque dans les venvs et conteneurs | VPS, tour | DÉCIDÉ | 22:15 | à mesurer |
| 115 | Découverte de services native de Nomad (provider nomad, contrôles de santé) | hashicorp/nomad (★17 170) | chaque service lancé par Nomad s'inscrit et se fait vérifier | tour, VPS, portable | DÉCIDÉ (avec Nomad) | 22:15 | à mesurer |
| 116 | Nomad check + check_restart (sonde de vie qui teste la vraie réponse, relance auto) | hashicorp/nomad (★17 170) | empêche un module de rester sans répondre : Nomad le relance seul | tour, VPS, portable | DÉCIDÉ 22:15 (LiteLLM est le premier module à passer sous Nomad, après l'étape 7a) | 22:15 | à mesurer |
| 117 | systemd WatchdogSec (sd_notify) | systemd | relance un module figé qui ne signale plus qu'il vit | VPS, tour | DÉCIDÉ 22:15 (seulement pour les modules qui parlent sd_notify) | 22:15 | à mesurer |
| 118 | Alias de modèles LiteLLM = point unique de bascule de moteur | BerriAI/litellm (★65 091) | chaque programme appelle un nom (alias) ; changer le moteur = changer la cible de l'alias à un seul endroit | VPS | DÉCIDÉ 22:19 (aujourd'hui des programmes appellent encore des moteurs en direct) | 22:19 | à mesurer |
| 119 | Appels LLM texte de Honcho (deriver, dialectic) via un alias LiteLLM | plastic-labs/honcho + BerriAI/litellm | Honcho suit la bascule Claude / GLM comme le reste | tour, VPS | DÉCIDÉ 22:19 (aujourd'hui : Claude haiku par la route /claude de la porte) | 22:19 | à mesurer |
| 120 | Embeddings de Honcho sur nomic-embed-text | ollama/ollama | vecteurs de la mémoire ; changer de modèle = recalculer tous les vecteurs | tour (conteneur honcho-ollama) | EN SERVICE (gardés sauf décision contraire d'Ocyan) | 22:19 | à mesurer |
| 121 | Rappel garde_glm (callback LiteLLM) | maison dans BerriAI/litellm | plafond et garde des appels GLM | VPS | ROUGE avec LiteLLM | 22:04 | à mesurer |
| 122 | Dependabot | dependabot (GitHub) | mises à jour des dépendances | GitHub | REJETÉ 21:28 (Renovate couvre tous les types de fichiers) | 21:28 | s.o. |
| 123 | Fleet | fleetdm/fleet (★7 373) | pilote osquery sur beaucoup de machines | aucun | REJETÉ 22:15 (inutile pour 3 machines) | 22:15 | s.o. |
| 124 | Docker Engine | moby/moby | fait tourner les conteneurs (Honcho, Redis, Langfuse, Open WebUI) | VPS, tour | EN SERVICE | 22:04 | à mesurer |
| 125 | Plugin Hermes empire-glm | maison (plugin Hermes) | branche Hermes sur GLM | VPS | EN SERVICE (activé dans config.yaml) | 22:06 | à mesurer |
| 126 | Plugin Hermes langfuse | NousResearch/hermes-agent | traces de Hermes vers Langfuse | VPS | EN SERVICE (activé) | 22:06 | à mesurer |
| 127 | Plugin Hermes google | NousResearch/hermes-agent | outils Google | VPS | NON DISCUTÉ (activé) | 22:06 | à mesurer |
| 128 | Plugin Hermes hermes-mobile-app-connector | NousResearch/hermes-agent | appli mobile de Hermes | VPS | NON DISCUTÉ (activé) | 22:06 | à mesurer |
| 129 | Plugins Hermes qqbot et weixin | NousResearch/hermes-agent | messageries chinoises | VPS | NON DISCUTÉ (activés, sans usage connu : à trancher) | 22:06 | à mesurer |
| 130 | Plugin Hermes empire-parler | maison (plugin Hermes) | parole | VPS | PAUSE (désactivé dans config.yaml) | 22:06 | à mesurer |
| 131 | Plugin Hermes empire-garde-sortie (GARDE r25) | maison (plugin Hermes) | garde la sortie de Hermes | VPS | EN SERVICE (activé) | 22:06 | à mesurer |
| 132 | Crochets jev_pre_llm.py + jev_routes.py | maison (crochets Hermes) | contexte avant chaque appel (mémoire, routes, Honcho) | VPS | EN SERVICE ; appelle encore Mem0 (ligne 287) : étape 7 | 22:04 | à mesurer |
| 133 | routeur_modeles.py (cran « libre » qwen) | maison | choisit le modèle par classe d'appel | VPS | ROUGE pour le cran libre (tunnel 11434 coupé) : étape 7 vers GLM | 22:04 | à mesurer |
| 134 | crochet_fond.py (STORM, GraphRAG, contradicteur) | maison | travail de fond du crochet | VPS, tour | EN SERVICE ; STORM et contradicteur appellent qwen : étape 7 | 22:04 | à mesurer |
| 135 | contradicteur.py + banc_refus.py | maison | objections, banc de refus | VPS | ROUGE probable (qwen local) : étape 7 | 22:04 | à mesurer |
| 136 | pointer.sh / point_prod.sh (lots 1-10, 21-30) | maison autour de Gatus | pointent les sondes production | VPS | EN SERVICE ; listes encore l02 et l24 : étape 7 | 22:04 | à mesurer |
| 137 | coeur-veille | maison | veille du système | VPS | NON MESURÉ (composant du squelette) | 21:20 | à mesurer |
| 138 | gate_heartbeat.sh + filtre wakeAgent | maison | réveil de l'agent seulement quand utile | VPS | EN SERVICE (preuve 11/11) | 21:20 | à mesurer |
| 139 | heartbeat-ame | maison | battement de l'âme | VPS | ROUGE (battement absent depuis 40 min) | 22:04 | à mesurer |
| 140 | audit-doctrine | maison | audit de la doctrine | VPS | NON MESURÉ (composant du squelette) | 21:20 | à mesurer |
| 141 | SOUL.md règles 31 à 33 | maison (Hermes) | doctrine de Hermes | VPS | EN SERVICE (fichier lu par Hermes) | 21:20 | à mesurer |
| 142 | socle/SOCLE.md + skill doctrine-quota | maison (skill Hermes) | règles de quota | VPS | EN SERVICE (fichier) | 21:20 | à mesurer |
| 143 | strangler-executeur | maison | remplace l'ancien code petit à petit | VPS | ROUGE (battement absent depuis 5 h) | 22:04 | à mesurer |
| 144 | cerveau_entite | maison | cerveau de l'entité | VPS | NON MESURÉ (composant du squelette) | 21:20 | à mesurer |
| 145 | GARDE CoVe | maison | vérification en chaîne des réponses | VPS | NON MESURÉ (composant du squelette) | 21:20 | à mesurer |
| 146 | claude-tache, claude-empire | maison | lancent des tâches Claude | VPS | NON MESURÉ (composant du squelette) | 21:20 | à mesurer |
| 147 | bureau.ps1 | maison | pilote le portable Windows | portable | EN SERVICE (sonde l44 verte) | 21:20 | à mesurer |
| 148 | verifier-live | maison (outil du connecteur) | état des sondes pour Claude | VPS | EN SERVICE (lu à 22:04) | 22:04 | à mesurer |
| 149 | budget_glm.json + passation_quota.md | maison | budget GLM et passation de quota | VPS | EN SERVICE (bascule ACTIVE niveau 100) | 22:04 | à mesurer |
| 150 | suite-chemin-critique.service + chemin_critique.md | maison | ordre des étapes du chemin critique | VPS | EN SERVICE ; chemin_critique.md pas à jour depuis 04:32 ET | 21:20 | à mesurer |
| 151 | minuteurs battants (bascule-passation, branchements-sonde, canal-approuver, wow-service-client) | maison (systemd timers) | tâches planifiées avec battement Gatus | VPS | ROUGE (4 battements absents) | 22:04 | à mesurer |
| 152 | CNCF Landscape | cncf/landscape (★10 049) | carte officielle des outils cloud par catégorie, pour trouver le module le plus qualifié | aucun (site de référence) | DÉCIDÉ 22:30 (outil de choix) | 22:30 | à mesurer |
| 153 | OSS Insight | pingcap/ossinsight (★2 544) | compare les dépôts : étoiles, activité, contributeurs | aucun (site de référence) | DÉCIDÉ 22:30 (outil de choix) | 22:30 | à mesurer |
| 154 | OpenSSF Scorecard | ossf/scorecard (★5 926) | note la santé et la sécurité d'un dépôt avant de l'adopter | GitHub Actions du dépôt | DÉCIDÉ 22:30 | 22:30 | à mesurer |
| 155 | Plugin Tech Radar de Backstage | backstage/community-plugins (★433) | montre pour chaque module : adopter, essayer, évaluer, retirer | tour (avec Backstage) | DÉCIDÉ 22:30 (après Backstage) | 22:30 | à mesurer |
| 156 | Build Your Own Radar | thoughtworks/build-your-own-radar (★2 601) | radar des technologies à partir d'un fichier | tour | PROPOSÉ 22:30 (le plugin Backstage fait la même chose dans le catalogue) | 22:30 | s.o. |
| 157 | Dates de revue des ADR | npryce/adr-tools (★5 806) | chaque décision porte une date de revue pour être revérifiée | VPS | DÉCIDÉ 22:30 | 22:30 | à mesurer |
| 158 | Conftest (règles OPA appliquées au dépôt) | open-policy-agent/conftest (★3 319) | chasse au fait maison : la CI refuse tout composant absent du registre ou marqué REJETÉ | GitHub Actions | PROPOSÉ 22:40 (1re pièce de la chasse au fait maison) | 22:40 | s.o. |
| 159 | Règles Semgrep « fait maison » | semgrep/semgrep (★18 348) | chasse au fait maison : repère dans le code les copies maison de fonctions qu'un module officiel fait déjà (proxy, liste d'appelants, file d'attente) | GitHub Actions | PROPOSÉ 22:40 (Semgrep déjà au registre, ligne 53 ; ici ses règles dédiées) | 22:40 | s.o. |
| 160 | Renovate replacement rules (replacementName) | renovatebot/renovate (★23 518) | chasse au fait maison : remplace un paquet abandonné ou maison par son successeur officiel, par pull request | GitHub | PROPOSÉ 22:40 (dépend de Renovate, attend ton clic OAuth) | 22:40 | s.o. |
| 161 | OpenRewrite | openrewrite/rewrite (★4 039) | réécriture automatique de code (migrations) | aucun | REJETÉ 22:40 pour Python (fait pour Java ; rewrite-python ★33 trop jeune) ; gardé comme référence | 22:40 | s.o. |
| 162 | LibCST (codemods Python) | Instagram/LibCST (★1 979) | réécriture automatique du code Python maison vers l'appel du module officiel | GitHub Actions | PROPOSÉ 22:40 (équivalent Python d'OpenRewrite) | 22:40 | s.o. |
| 163 | LiteLLM virtual keys (clés par appelant) | BerriAI/litellm (★65 091) | identité, budget et modèles permis par appelant : candidat officiel pour remplacer la liste d'appelants maison de la porte | VPS | PROPOSÉ 22:40 (1er cas de la chasse au fait maison ; touche ta porte, attend ton oui) | 22:40 | s.o. |
| 164 | Bifrost (passerelle LLM) | maximhq/bifrost (★10 458) | passerelle LLM | aucun | À L'ÉTUDE 22:40 (candidat face à LiteLLM + porte) | 22:40 | s.o. |
| 165 | Portkey AI Gateway | Portkey-AI/gateway (★13 517) | passerelle LLM | aucun | À L'ÉTUDE 22:40 (était REJETÉ « pour l'instant » à 04:24) | 22:40 | s.o. |
| 166 | Agent Router (ex Envoy AI Gateway) | theagentrouter/agent-router (★2 526, bâti sur Envoy Gateway) | passerelle LLM sur Envoy | aucun | À L'ÉTUDE 22:46 (dépôt confirmé) | 22:46 | s.o. |
| 167 | TensorZero | tensorzero/tensorzero (★11 704) | passerelle LLM + optimisation | aucun | À L'ÉTUDE 22:40 (dernier envoi juin 2026) | 22:40 | s.o. |
| 168 | Kong AI Gateway | Kong/kong (★44 492) | passerelle API avec greffons IA | aucun | À L'ÉTUDE 22:40 | 22:40 | s.o. |
| 169 | agentgateway | agentgateway/agentgateway (★6 846) | passerelle LLM et agents (MCP, A2A) : une cible active par nom, bascule par une ligne Git, aucun repli | VPS | PROPOSÉ 22:46 (proposition prête : audit-modules/agentgateway ; mode vérifier après 7c ; rien sur le VPS sans ton oui) | 22:46 | s.o. |
| 170 | new-api | QuantumNous/new-api (★53 561) | passerelle LLM | aucun | À L'ÉTUDE 22:46 | 22:46 | s.o. |
| 171 | claude-code-router | musistudio/claude-code-router (★38 606) | aiguille Claude Code vers d'autres moteurs | aucun | À L'ÉTUDE 22:46 | 22:46 | s.o. |
| 172 | Higress | higress-group/higress (★9 969) | passerelle IA sur Envoy | aucun | À L'ÉTUDE 22:46 | 22:46 | s.o. |
| 173 | MoneyPrinterTurbo (« Montage MPT ») | harry0703/MoneyPrinterTurbo (★149 292) | montage vidéo automatique | VPS (vole + venv mpt) | NON MESURÉ 22:46 (cloné, usage à confirmer) | 22:46 | à mesurer |
| 174 | Voyager | MineDojo/Voyager (★7 376, dernier envoi avril 2024) | agent qui apprend des compétences | VPS (vole) | NON MESURÉ 22:46 (cloné, plus suivi depuis 2024) | 22:46 | à mesurer |
| 175 | Postiz (version postiz-cheap) | SamurAIGPT/postiz-cheap (★1 461), fourche de gitroomhq/postiz-app (★43 841) | programmation des publications réseaux sociaux | VPS (vole) | NON MESURÉ 22:46 (la fourche installée, pas l'original) | 22:46 | à mesurer |
| 176 | shopify-mcp | GeLi2001/shopify-mcp (★253) | boutique Shopify pour Hermes | VPS (vole + shopify-mcp-hermes.sh) | NON MESURÉ 22:46 | 22:46 | à mesurer |
| 177 | DSers MCP | dsers/dsers-mcp-server (★23) | dropshipping DSers pour Hermes | VPS (vole) | NON MESURÉ 22:46 | 22:46 | à mesurer |
| 178 | Instaloader | instaloader/instaloader (★14 131) | téléchargement Instagram | VPS (vole + venv) | NON MESURÉ 22:46 | 22:46 | à mesurer |
| 179 | instagram-account-mcp | joinhackyard/instagram-account-mcp (★2) | compte Instagram pour Hermes | VPS (vole) | NON MESURÉ 22:46 (★2 : très jeune) | 22:46 | à mesurer |
| 180 | librosa | librosa/librosa (★10 126) | analyse audio (rythme des montages) | VPS (vole + 2 venvs) | NON MESURÉ 22:46 | 22:46 | à mesurer |
| 181 | auto-subtitle | m1guelpf/auto-subtitle (★2 302, dernier envoi juillet 2024) | sous-titres automatiques | VPS (vole + venv autosub) | NON MESURÉ 22:46 (plus suivi depuis 2024) | 22:46 | à mesurer |
| 182 | ProactiveAgent | thunlp/ProactiveAgent (★702) | agent qui prend l'initiative | VPS (vole) | NON MESURÉ 22:46 | 22:46 | à mesurer |
| 183 | analytix | parafoxia/analytix (★45) | statistiques YouTube | VPS (vole) | NON MESURÉ 22:46 | 22:46 | à mesurer |
| 184 | GPT Researcher | assafelovic/gpt-researcher (★31 189) | recherche web automatique | VPS (vole) | NON MESURÉ 22:46 | 22:46 | à mesurer |
| 185 | browser-use | browser-use/browser-use (★123 604) | pilotage de navigateur par un agent | VPS (venv browseruse) | NON MESURÉ 22:46 | 22:46 | à mesurer |
| 186 | Guardrails AI | guardrails-ai/guardrails (★7 693) | validation des sorties LLM | VPS (venv guardrails) | NON MESURÉ 22:46 | 22:46 | à mesurer |
| 187 | MediaPipe | google-ai-edge/mediapipe (★38 179) | vision (visages, poses) | VPS (venv mediapipe) | NON MESURÉ 22:46 | 22:46 | à mesurer |
| 188 | Hermes self-evolution | NousResearch/hermes-agent-self-evolution (★5 965, à confirmer : venv self-evolution) | Hermes améliore ses propres compétences | VPS (venv) | NON MESURÉ 22:46 | 22:46 | à mesurer |
| 189 | CUE | cue-lang/cue (★6 377) | options éteintes : compare le schéma complet des options d'un module (valeurs par défaut) à notre config réelle | GitHub Actions + VPS (mode vérifier) | PROPOSÉ 22:51 (pièce 1 de l'audit des options éteintes) | 22:51 | s.o. |
| 190 | OpenFeature | open-feature/spec (★1 311) | options éteintes : chaque fonction de notre propre code passe par un interrupteur nommé et visible | VPS | PROPOSÉ 22:51 (pour notre code, pas pour les modules officiels) | 22:51 | s.o. |
| 191 | flagd | open-feature/flagd (★1 037) | options éteintes : le service qui tient les interrupteurs OpenFeature dans un fichier du dépôt | VPS | PROPOSÉ 22:51 (va avec OpenFeature) | 22:51 | s.o. |
| 192 | MADR (Markdown Architectural Decision Records) | adr/madr (★2 732) | format des décisions d'architecture, remplace adr-tools qui n'est plus suivi | dépôt | PROPOSÉ 23:10 (verdict de l'audit : adr-tools à remplacer) | 23:10 | s.o. |
| 193 | Backstage Tech Insights | backstage/community-plugins (★433, plugin tech-insights) | vérifie chaque composant du catalogue contre des règles (version, sonde, option) | Backstage | PROPOSÉ 23:10 (va avec Backstage) | 23:10 | s.o. |
| 194 | Nomad Autoscaler (mise à l'échelle des apps + du cluster) | hashicorp/nomad-autoscaler (★479, v0.6.0, MPL-2.0, poussé le 06/12/2026) | étend le travail partout où il y a des ressources libres (« comme l'eau ») : plus de copies d'une app quand elle est chargée, et un appareil de plus quand le cluster manque de place | tour (dépend de Nomad) | DÉCIDÉ 23:12 (dépend de Nomad, rien installé tant que Nomad ne tourne pas) | 23:12 | à mesurer |
| 195 | GPTCache | zilliztech/GPTCache (★8 243) | cache sémantique | aucun | REJETÉ 22:15 (LiteLLM a déjà son cache, plus suivi) | 22:15 | s.o. |
| 196 | Protocole A2A (cartes d'agents) | a2aproject/A2A (★26 976) | agents qui se parlent | aucun | PROPOSÉ (Backstage n'a pas encore de type officiel pour les agents A2A) | 22:10 | s.o. |
| 197 | Registre MCP officiel | modelcontextprotocol/registry (★7 571) | liste des serveurs MCP | aucun | PROPOSÉ | 22:10 | s.o. |
| 198 | Conteneur honcho-ollama (embeddings nomic-embed-text) | ollama/ollama + plastic-labs/honcho | vecteurs de la mémoire Honcho | tour (Docker) | EN SERVICE (redémarré seul par Docker après l'arrêt de 22:00) | 22:04 | à mesurer |
| 199 | LatentMAS | Gen-Verse/LatentMAS | communication latente entre agents | tour | NON DISCUTÉ (trouvé dans branchements.json) | 22:04 | à mesurer |
| 200 | Qdrant (stockage de Mem0) | qdrant/qdrant | vecteurs de Mem0 | VPS | RETIRÉ avec Mem0 (données gardées) | 21:49 | s.o. |
| 201 | agent_crewai.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 202 | battements-minuteurs (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 203 | cloudflare-n4yc0 (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 204 | evaluateurs-traces (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 205 | graphe_ressources_inventaire.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 206 | guard_flagornerie.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 207 | guard_regles.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 208 | honcho_nourrir.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 209 | langfuse-import (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 210 | langfuse-retention (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 211 | liaison_entites (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 212 | mem0_service.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 213 | openhands_reparateur.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 214 | optimiser_juge.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 215 | otlp_phoenix.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 216 | prefect_departs (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 217 | prix_litellm.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 218 | rag_skills.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 219 | reconciliateur (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 220 | remediation_runbooks.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 221 | repli_refus.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 222 | rythme_kanban (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 223 | signal_routellm.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 224 | sonde_branchement.sh (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 225 | sonde_flow.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 226 | ventes_affiliation (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 227 | verif_atomes.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
| 228 | verif_modules.py (fichier ou dossier maison) | à identifier | rôle à lire dans le code | VPS (~/empire-ia/vole) | MAISON À REMPLACER (trouvé par l'inventaire, module officiel à trouver) | inventaire | à mesurer |
