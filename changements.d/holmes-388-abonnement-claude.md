### HolmesGPT (#388) branché sur l'abonnement Claude (Opus 4.8) par le proxy LiteLLM (FOCUS point 5, Refs #1084, #1072, #49)

## 02/01 : session Claude, HolmesGPT utilise l'abonnement Claude, plus GLM (FOCUS point 5)

Ocyan 02/01 : « tu fais juste utiliser l'expérimental direct SDK de l'abonnement Claude … branche ça à HolmesGPT » ;
« on n'utilise QUE Opus 4.8 » ; « arrête de dire jamais l'abonnement Claude quand c'est pas vrai ».

Chemin PROUVÉ live le 02/01 avant de livrer : curl `/v1/messages` par le proxy avec `Authorization: Bearer <jeton
OAuth>` + `x-litellm-api-key: <clé maîtresse>` → 200 ; puis le vrai conteneur HolmesGPT 0.50.0 → 7,7 Ko de diagnostic
réel (toolsets chargés, enquête rendue). Le proxy ajoute lui-même l'en-tête bêta OAuth (route anthropic/*).

- roles/holmes_garde : modèle `openai/glm-flash` → `anthropic/claude-opus-4-8` ; `config.yaml` gagne `api_base` (racine du
  proxy, le fournisseur anthropic de litellm poste sur `{base}/v1/messages`) ; la clé bidon `proxy-passage-sans-cle` (qui
  donnait 401) disparaît.
- Auth hors Git, jamais sur la ligne de commande : le rôle lit à CHAQUE passage le jeton OAuth (`~/.claude/.credentials.json`,
  rafraîchi par Claude Code) et la clé maîtresse (`~/.config/empire/passage-litellm.env`), et les pose dans un fichier
  `EXTRA_HEADERS` 0600 ; HolmesGPT (holmes/core/llm.py) lit cette variable et la passe à `litellm.completion(extra_headers=…)`.
  L'unité par-alerte le charge par `EnvironmentFile` + `-e EXTRA_HEADERS`. Le jeton reste donc toujours frais.
- Porte de quota GLM (Ghost) retirée : l'abonnement Claude ne passe pas par Ghost ; le canari tourne à chaque passage.
- Faux vert corrigé : HolmesGPT sort rc=0 même sur une config invalide (ex. `model_list` rejeté). `empire_holmes_canari_ok`
  exige désormais rc 0, octets>0 ET pas de signature d'erreur de config/auth ; le SLO `slo/holmesgpt.yaml` consomme `_ok`.
- Le canari se DÉCRIT : `empire_holmes_canari_quota` (1 = plafond de l'abonnement Claude, 429/overage) distingue un
  plafond d'abonnement d'une vraie panne du module.
- Mentions fausses purgées : « jamais l'abonnement Claude » / « les conditions d'Anthropic interdisent » retirées des
  defaults, du template d'unité, du template de config, de tasks, de `slo/holmesgpt.yaml` et de la fiche `docs/SLO_MODULES.json`.
- Test : tests/test_holmes_abonnement_claude.py (rouge sur main : GLM + clé bidon + fausse mention + SLI faible ; vert sur la tête).
- Pannes connues : docs/erreurs_connues/holmes_garde.md (4 lignes ajoutées le 02/01, dont le constat de compte).
- Limite connue, à régler côté compte : au 02/01 Opus 4.8 répond 429 (le VPS est sur un abonnement **Max 20x**, pas Ultra ;
  allocation Opus hebdo épuisée, overage `out_of_credits`). Haiku 200 sur le même compte. Le câblage est correct : HolmesGPT
  passe au vert dès qu'Opus répond (connecter Ultra sur le VPS, activer des crédits/overage, ou attendre le reset ~07/01).
