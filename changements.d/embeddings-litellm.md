## 28/12 ~21:57Z : embeddings nomic-embed-text EN SERVICE via porte LiteLLM répartie (module 195, FOCUS point 6)

Module 195 (le service d'embeddings : un vecteur de 768 nombres par texte, pour Honcho, Graphiti et BERTopic)
codifié de 1.0 vers PROBATION EN SERVICE (4.5), sur une VRAIE mesure de vecteur par appareil, prouvée en live.
Refs #777 (honcho-ollama #195 : preuve de travail embeddings, lever le plafond 4.0). Sert aussi #845 (mettre
`embed-router` au dépôt), #742 (embedder Graphiti injoignable), #755 (bertopic-groupes sur un Ollama occupé) et
#746/#758 (vecteurs Honcho en échec, Ollama du job honcho sans limite). Aucun secret au dépôt ; choix techniques
sous [D-37]/[R-18] ; un modèle d'embedding n'est pas un LLM, permis partout [D-23].

**La panne (docs/erreurs_connues/embeddings_nomic.md).** Le point d'embedding unique `honcho-ollama` de la tour
(`tour:11434`) était mort : Honcho (dériveur `representation` vide, 98 vecteurs en échec) et Graphiti (base vide,
épisodes `Connection error`) bloqués ensemble. `/api/tags` répond 200 même gelé : il ne prouve rien.

**L'architecture (répartie, native Nomad, sans traefik, sans module neuf).**

- `nomad/jobs/ollama-embed.nomad.hcl` : un moteur `ollama-embed` nomic-embed-text par appareil de calcul
  (portable_linux 16 Gio, portable1-3 2,6-3,3 Gio), port uniforme 11435. Contrôle de santé `vrai-vecteur` qui
  DEMANDE un vrai vecteur (POST `/v1/embeddings`) avec `check_restart` : il relance un moteur gelé (prouvé en live —
  portable1 relancé 6×, portable2 4×, portable3 2× ; portable_linux jamais). `/api/tags` ne suffisait pas.
- `nomad/jobs/porte-litellm.nomad.hcl` : second groupe `embed-router` de la porte LiteLLM (module 23, déjà EN
  SERVICE) sur `100.64.0.1:4001`. Un seul `model_name` nomic-embed-text, un déploiement par appareil, même modèle
  partout, aucun repli vers un autre modèle. Reprises (`num_retries: 6`), mise à l'écart d'un appareil en échec
  (`cooldown_time: 180`, `allowed_fails: 1`), `timeout: 20`. **`weight` (mesuré 28/12)** : un gros lot (~98 textes)
  passe en ~2,4 s sur le gros moteur mais ÉTRANGLE un étriqué (>60 s) ; `simple-shuffle` pur n'y arrivait pas (408
  Request Timeout à répétition). Poids 8 contre 1 → on PRÉFÈRE l'appareil capable SANS l'épingler (les étriqués
  restent bons pour un embed seul et comme repli ; le gros peut dormir). Après le poids : lot de 98 en 5-7 s,
  4 essais sur 4, là où il expirait à 150 s. Empreinte 200 MHz / 640 Mio sur le VPS (140 MHz libres, n'évince plus
  Gatus ni ntfy — #845).
- `nomad/jobs/canari-embeddings.nomad.hcl` (NOUVEAU, remplace la série morte de #777) : job périodique de la tour
  (cron 8,23,38,53) qui POSTE un vrai embed à CHAQUE moteur ET à la porte, puis écrit le textfile node_exporter
  `empire_embeddings_canari_ok{appareil=...}` (portable_linux, portable1-3, porte). Écriture atomique et NON
  destructrice (garde le dernier bon relevé ; un échec réel écrit 0, pas un clobber).
- `slo/embeddings.yaml` (NOUVEAU) + `embeddings` ajouté à `verite_slo` : SLO sloth `embeddings-vecteurs` sur la
  disponibilité du vecteur par la porte. Fiche 195 : `preuve.travail = sloth embeddings/embeddings-vecteurs`,
  `preuve.canari` sur `empire_embeddings_canari_ok` (copies 4 des 5 séries, `max_over_time[2h]` → robuste au
  battement des petits moteurs). `cle_sonde`, `sli_requete` et `verificateur` ne commencent plus par « sonde à
  poser » (plafond 4.0 levé).

**Les trois services repointés sur la porte (route naturelle, FOCUS point 3).**

- Honcho : dériveur sur `100.64.0.1:4001`. Arriéré de vecteurs en échec RÉSORBÉ en live (98 → 0 ; file `queue` :
  0 item non traité en erreur ; nouveaux webhooks traités au fil de l'eau). Prouve #777/#746/#758.
- Graphiti : embedder `config.yaml` sur `100.64.0.1:4001` (le LLM reste sur la passerelle 25798, inchangé).
  `graphiti-preuve` forcé en live → `POST 100.64.0.1:4001/v1/embeddings 200 OK` (plus de 408). Prouve #742.
- BERTopic (`roles/prefect_worker`) : `bertopic_groupes.py` passe de l'API Ollama `/api/embed` à l'API OpenAI
  `/v1/embeddings` de la porte, `EMPIRE_OLLAMA_URL` → `100.64.0.1:4001` ; parsing de la réponse OpenAI aligné par
  `index`. 15 tests pytest verts. Prouve #755. (Prend effet au prochain déploiement du rôle ; ansible-pull arrêté
  [D-29], à pousser à la main.)

**Preuve en live.** `empire:module:niveau{numero="195"}` à 4.5 (illisible 0) une fois la fenêtre Sloth remise des
~25 min de coupure de la porte (19:11-20:07Z) qu'a provoquées l'ancien `embed-router` surdimensionné avant
right-size — coupure réelle, désormais résolue par le poids ; la remontée du niveau est honnête, pas forcée. Jamais
un test retiré d'une fiche pour monter le niveau.

ansible-pull est arrêté ([D-29]) : les jobs Nomad ci-dessus sont déjà en service en live ; après fusion, pousser
`roles/prefect_worker` à la main.
