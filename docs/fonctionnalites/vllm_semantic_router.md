# Carte des fonctionnalités : vLLM Semantic Router

Règle [R-17]. Remplaçant décidé du routeur maison `vole/routeur_semantique.py` (chantier zéro maison, issue #19 ; Ocyan
16/12 17:13 et 19/12 05:57Z). Ocyan 19/12 07:04Z : avant d'ajouter quoi que ce soit au registre, prouver que c'est le
meilleur module officiel de sa catégorie (section « Meilleur de sa catégorie » ci-dessous).

- Module : vLLM Semantic Router, dépôt vllm-project/semantic-router, ligne du registre 306
- Version figée : v0.5.0 (02/12/2026), image `ghcr.io/vllm-project/semantic-router/vllm-sr:v0.5.0`, digest
  `sha256:ec2ff450838e5caefbf97e1834319e12e740765f99296cda70a1f17b7fd07c28` (registre ghcr lu le 19/12) ; CLI `vllm-sr`
  0.5.0 de PyPI (dernière publiée, lue le 19/12). Aucune v0.5.1 publiée au 19/12.
- Sources lues : README, config/config.yaml (référence complète v0.5), config/README.md, website/docs/installation/
  installation.md et docker.md, website/docs/system-one/deploy/deployments.md, website/docs/tutorials/signal/overview.md,
  systemone.md, application/refusal.md, tools/docker/README.md ; contrat de configuration du CLI
  (`vllm-sr config schema`, `config init`, `config validate`, joués le 19/12).
- Lu le : 19/12/2026, par : session pieces

## Meilleur de sa catégorie (routage des requêtes vers le bon modèle)

Étoiles et dernier commit lus le 19/12 par l'API de recherche GitHub.

| module | ★ | dernier commit | verdict |
|---|---|---|---|
| vllm-project/semantic-router | 6 772 | 19/12/2026 | retenu : seul routeur dédié et actif avec signaux par règles, questions au modèle de décision, refus détecté sur la réponse, bascule vers le candidat suivant (algorithme `escalate`), extension ExtProc d'agentgateway |
| katanemo/plano | 7 150 | 13/12/2026 | écarté : 2e passerelle complète, doublon d'agentgateway (décision 3) |
| Portkey-AI/gateway | 13 527 | 20/11/2026 | écarté : routage par règles seulement, passerelle en doublon |
| BerriAI/litellm, stratégie `auto_router` | 65 304 | 19/12/2026 | gardé en réserve : fonction de la porte déjà décidée, ressemblance avec des exemples (bibliothèque aurelio) ; ni refus sur la réponse ni bascule |
| aurelio-labs/semantic-router | 4 083 | 08/12/2026 | écarté : bibliothèque, c'est elle que la pièce maison emballe |
| NVIDIA-NeMo/Switchyard | 3 910 | 18/12/2026 | écarté : serveur marqué démo |
| ulab-uiuc/LLMRouter | 3 129 | 02/12/2026 | écarté : projet de recherche |
| lm-sys/RouteLLM | 5 790 | 10/08/2024 | écarté : figé depuis 2024 |

## Fonctionnalités

| fonctionnalité | ce qu'elle fait | réglage (fichier ou clé) | état | raison si OFF ou SANS OBJET | travail maison qu'elle peut remplacer |
|---|---|---|---|---|---|
| écoute compatible OpenAI | reçoit les requêtes de chat et choisit le modèle | `listeners[]` | À ACTIVER | | routage des modèles de routeur_modeles.py |
| signal `keyword` | règles de mots ou d'expressions, sans modèle | `recipes[].signals.keyword` | À ACTIVER | | partie « mots » du repérage des refus |
| signal `systemone` | question écrite en clair posée au modèle de décision (oui/non, choix, score) | `recipes[].signals.systemone` | À ACTIVER | demande un modèle de décision sur le CPU (Decision-2.0-Kai-0.6B, questions à nous) | « refus probable » avant l'envoi |
| signal `refusal` | le modèle de décision lit la réponse : a-t-elle refusé ? | `recipes[].signals.refusal` + plugin de réponse | À ACTIVER | lu seulement par un plugin de réponse, jamais par une décision (doc application/refusal.md) | crochet de refus de Claude vers GLM |
| algorithme `escalate` | passe au candidat suivant quand la réponse refuse (`accept.refusal: false`) | `decisions[].algorithm` | À ACTIVER | panne connue 3 (erreurs_connues) avant usage | règle GLM d'Ocyan, cas (b) « ce que Claude refuse » |
| modèle de décision par défaut vela3-fast | toutes les questions intégrées | `global.model_catalog.deployments.primary` | OFF | environ 7 Go une fois chargé (12 Gio conseillés) : aucune machine ne les a libres le 19/12 (etat/eau.txt) ; un déploiement que rien n'appelle ne démarre pas | |
| tableau de bord (Dashboard) | configuration et inspection | `vllm-sr serve` | SANS OBJET | la vue unique est Backstage (charte, règle 7) ; le routeur tourne seul en job Nomad | |
| mesures Prometheus | `vsr_*`, dont `vsr_model_runtime_*` | port 9190 `/metrics` | À ACTIVER | | |
| API de gestion | valider et recharger la configuration | port 8080 | À ACTIVER | | |

## Travaux maison que ce module peut reprendre

| pièce maison | fonctionnalité qui la remplace | preuve à obtenir |
|---|---|---|
| `vole/routeur_semantique.py`, partie 2 (refus probable vers GLM) | `escalate` + `refusal`, ou `systemone` avant l'envoi | une requête que Claude refuse repart vers GLM, lue dans les mesures du routeur |
| `scripts/routeur_modeles.py` | décisions et `modelRefs` | chaque requête passe par le routeur, compte dans `vsr_*` |

## Ce que ce module ne fait pas

- Pas de signal par ressemblance avec des exemples en v0.5 : la liste des signaux de `vllm-sr config schema` (20 types)
  n'a pas d'« embedding » ; l'embedding sert au rappel d'autres fonctions. Partie 1 de la pièce maison (quelle ligne de
  config/frustrations_ocyan.md concerne ce message) : mémoire, pas routage ; remplaçant Honcho (plastic-labs/honcho),
  déjà en marche, à caler avec la session hermes (#22).
