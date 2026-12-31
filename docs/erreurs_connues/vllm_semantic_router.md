# Erreurs connues : vLLM Semantic Router (vllm-project/semantic-router)

Base d'erreurs connues, [R-15], écrite AVANT l'installation (chantier zéro maison, issue #19).

- Version figée : v0.5.0 (02/12/2026), image ghcr digest sha256:ec2ff450… (docs/fonctionnalites/vllm_semantic_router.md)
- Lu le : 19/12 07:40Z, par : session pieces
- Sources lues :
  - issues : `gh api search/issues` sur le dépôt, requêtes « docker memory CPU », « escalate refusal », « Kai-0.6B »,
    « model runtime OOM », « systemone CPU slow », « standalone backend litellm », « nomad » (0 résultat) ; 30 issues lues
  - notes de version : v0.5.0 seule publiée (PyPI vllm-sr 0.5.0, ghcr v0.5.0 ; v0.5.1 absente le 19/12)
  - doc : installation.md, docker.md, deployments.md, signal/overview.md, systemone.md, application/refusal.md
  - failles connues : scan Trivy de l'image à faire par le job trivy avant le premier lancement

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Mémoire épuisée au chargement du modèle de décision par défaut | vela3-fast tient environ 7 Go (12 Gio conseillés) | toutes | oui : tour 6,4 Gio libres et swap plein, VPS 7,8 Gio au total (etat/eau.txt du 19/12 02:06 ET) | 5 | 5 | 1 | aucun signal intégré qui l'appelle ; un déploiement que rien n'appelle ne démarre pas ; mémoire réservée par Nomad | test du job (à écrire avec lui) : aucune clé qui résout vers `primary` | deployments.md |
| 2 | Chaque essai d'un repli System One sur un modèle local s'arrête après 1 s, quel que soit timeout_ms | bogue du runtime local | v0.5.0 (corrigé sur main le 09/12, #8218) | oui si on déclare des déploiements de repli | 3 | 4 | 3 | aucun repli (`fallback`) déclaré tant que la version figée n'a pas le correctif | test de configuration (aucune clé fallback) | issue #8218 |
| 3 | La bascule (failover) rate les flux bloqués, les tours d'outil et les escalades, et cache ce qui a échoué | bogue du Looper | v0.5.0 (corrigé le 10/12, #8085 ; suite #9136 le 16/12) | oui : `escalate` est la fonction voulue (refus de Claude vers GLM) | 4 | 4 | 4 | escalate posé seulement sur une version qui contient #8085 et #9136 (prochaine version publiée) ; d'ici là, `systemone` avant l'envoi | essai bout en bout : requête refusée qui doit finir chez GLM | issues #8085, #9136 |
| 4 | Raisonnement non signé d'un modèle de chat envoyé à un modèle Anthropic après un changement de modèle | une session qui passe de GLM à Claude garde le raisonnement | v0.5.0 (corrigé le 16/12, #8372 ; essai encore rouge #9258) | oui : Claude et GLM alternent dans la même session | 4 | 3 | 4 | même condition que 3 ; Claude reste derrière la porte LiteLLM | essai bout en bout avec un tour GLM puis un tour Claude | issues #8372, #9258 |
| 5 | Erreurs de préparation réduites à un message fixe, journal du worker perdu | bogue ouvert | v0.5.0 (ouvert, #7377) | oui : diagnostic plus dur | 2 | 3 | 4 | journaux de la tâche Nomad gardés (bloc logs) | lecture du journal de la tâche au premier lancement | issue #7377 |
| 6 | Toute requête dont le modèle n'est déclaré ni comme entrée ni comme modèle reçoit 404 `model_not_found` | le routeur refuse un nom de modèle qu'il ne sert pas (api/router.md) | toutes | oui : en ExtProc sur toute la porte, les appels Claude aux noms concrets (claude-opus-…) tomberaient | 5 | 5 | 3 | l'ExtProc d'agentgateway n'est posé que sur la route des requêtes « empire/auto » (#49), jamais sur toute la porte ; un nom concret déclaré part sans routage | test du job : seule l'entrée empire/auto est routée | api/router.md, tutorials/global/entrypoints.md |
| 7 | Chaque remplacement du conteneur laisse 1,5 Go sur le disque (volume Docker anonyme) | l'image déclare `VOLUME /app/models` et y range le modèle ; le runtime lit `VLLM_SRUN_CACHE_DIR`, pas `HF_HUB_CACHE` | v0.5.0 | oui : 8 volumes orphelins, 12,2 Go, sur la tour le 31/12 (#826) | 3 | 5 | 4 | ajouté après coup, le 31/12 : `VLLM_SRUN_CACHE_DIR` dans le disque de l'allocation | tests/test_vllm_sr_cache_modele.py | tools/docker/Dockerfile.extproc (v0.5.0), model-runtime/reference/configuration.md |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 31/12 | disque de la tour presque plein, 12,2 Go de volumes orphelins | panne 7 | nomad/jobs/vllm-sr.nomad.hcl, tests/test_vllm_sr_cache_modele.py |
