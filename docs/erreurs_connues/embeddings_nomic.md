# Erreurs connues : embeddings nomic-embed-text (ollama/ollama + BerriAI/litellm)

Base d'erreurs connues (Known Error Database, ITIL 4), docs/RAPPELS.md [R-15], docs/PLAN_MISE_EN_SERVICE.md 5.1.
Module 195 (vecteurs de 768 nombres pour la mémoire de Honcho, Graphiti et BERTopic). Depuis le 28/12 les moteurs sont
répartis : 4 ollama-embed nomic-embed-text (un par appareil de calcul : portable_linux, portable1-3) derrière la porte
LiteLLM d'embeddings (groupe embed-router du module 23, 100.64.0.1:4001). Plus aucun moteur épinglé sur un seul appareil.

- Version figée : ollama (image du job nomad/jobs/ollama-embed.nomad.hcl), LiteLLM (local.litellm_image de
  nomad/jobs/porte-litellm.nomad.hcl), modèle nomic-embed-text.
- Lu le : 28/12 16:15 ET, par : session mégafusion embeddings
- Sources lues :
  - état live : alloc Honcho deriver (logs), job ollama-embed (4/4 healthy), canari-embeddings (empire_embeddings_canari_ok)
  - panne vécue en direct le 28/12 (voir le tableau « après installation »)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | /api/tags répond 200 alors que le moteur est figé | ollama garde son endpoint HTTP vivant même quand le moteur d'embeddings est bloqué (RAM saturée) ; une sonde /api/tags ne prouve donc rien | toutes | oui : c'est exactement ce qui a caché la panne du 28/12 (endpoint « vivant », vecteurs morts) | 5 | 4 | 5 | sonde de santé qui DEMANDE un vrai vecteur (POST /api/embed, vérifie 768 nombres) + check_restart (ollama-embed.nomad.hcl) ; le canari fait pareil par appareil | job ollama-embed check « vrai-vecteur » rouge → Nomad relance ; empire_embeddings_canari_ok{appareil} = 0 | panne 28/12 |
| 2 | un client pointé sur un seul endpoint d'embeddings meurt quand cet endpoint meurt | adresse figée (p. ex. tour:11434) dans la config de Honcho/Graphiti/BERTopic : aucune redondance, aucun repli sur un autre moteur | toutes | oui : panne #3 et #364 bloquées le 28/12 parce que le seul endpoint était mort | 5 | 4 | 3 | tous les clients pointent sur la porte LiteLLM (100.64.0.1:4001) qui répartit sur 4 moteurs ; eject d'un moteur en échec (allowed_fails, cooldown) ; même modèle partout, aucun repli vers un autre modèle | empire_embeddings_canari_ok{appareil="porte"} = 0 ; preuve repond du module 195 rouge | panne 28/12 |
| 3 | un petit appareil (2,6 Gio) s'étrangle sous un gros lot d'embeddings et finit par geler | ollama embed un lot (p. ex. 98 textes) en une requête, séquentiellement ; un appareil à faible RAM rame ou tombe sous pression mémoire | toutes, appareils à faible RAM | oui : les 3 réplicas d'origine tournaient sur des portables 2,6-3,3 Gio qui se figeaient à tour de rôle | 4 | 4 | 3 | répartition sur 4 moteurs dont un gros (portable_linux, 16 Gio) ; OLLAMA_NUM_PARALLEL=1 ; eject d'un moteur lent/figé par la porte puis reprise ailleurs ; check_restart relève un moteur gelé | empire_embeddings_canari_ok d'un appareil = 0 de façon récurrente | panne 28/12 |
| 4 | les lots de réconciliation de Honcho échouent en litellm.Timeout (408) | la porte LiteLLM a un délai par déploiement trop court pour un gros lot : un lot légitime de ~98 textes dépasse le délai et échoue sur TOUS les moteurs (petits comme gros), donc le retard ne se résorbe jamais | porte LiteLLM avec délai par déploiement < temps réel d'un lot | oui : vécu le 28/12 (ConnectError réglé, mais 408 Timeout sur les lots) | 4 | 4 | 3 | délai par déploiement dimensionné sur la latence réelle d'un gros lot sur le moteur capable (pas 10 s) ; l'eject d'un moteur mort reste assuré par allowed_fails:1 + cooldown_time, pas par un délai minuscule ; request_timeout large pour laisser une reprise finir sur le gros moteur | les anciens vecteurs en échec de Honcho ne se résorbent pas (reconciliation : failed > 0 qui ne descend pas) | panne 28/12 |
| 5 | WSL2 (réseau miroir) : impossible de lier le port 11434 sur portable_linux | le port 11434 est déjà tenu par un processus côté Windows, invisible du Linux ; ollama-embed sort en EADDRINUSE | portable_linux (WSL2 réseau miroir) | oui : c'est pour ça qu'ollama-embed n'avait pas d'alloc sur portable_linux | 3 | 3 | 4 | port uniforme 11435 sur tous les appareils (testé libre) dans ollama-embed.nomad.hcl | alloc ollama-embed de portable_linux en échec (exit 1) ; empire_embeddings_canari_ok{appareil="portable_linux"} absent | panne 28/12 |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 28/12 | #3 Honcho et #364 Graphiti bloqués à 4.0 ; vecteurs morts depuis le 24/12 | l'endpoint unique nomic-embed-text (tour:11434) était mort ; /api/tags répondait 200 (fausse vie) ; clients figés dessus ; 3 réplicas sur portables étriqués se figeaient | moteurs répartis (ollama-embed 4 appareils, port 11435) + porte LiteLLM d'embeddings ; sonde de santé « vrai vecteur » + check_restart ; canari-embeddings par appareil ; module 195 mesure un vrai vecteur sur chaque appareil |
| 28/12 | lots de réconciliation Honcho en litellm.Timeout 408, retard non résorbé | délai par déploiement de la porte (10 s) trop court pour un lot de 98 textes ; échec sur tous les moteurs | délai par déploiement relevé à la latence réelle d'un gros lot ; eject d'un moteur mort gardé par allowed_fails:1 + cooldown ; même modèle, aucun repli |
