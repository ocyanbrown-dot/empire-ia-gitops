## 17/12 23:55Z : Intégration, le proxy LiteLLM démarre (clé maîtresse), cause du code 2 d'ansible-pull
- Passage complet lancé 17:36 ET : seul échec, passage_litellm (bilan final rouge, donc code 2). Cause relevée par le rôle
  dans etat/passage_oblige_echec.txt (23:43Z) : LiteLLM v1.114 refuse de démarrer sans clé maîtresse
  (UnsafeMasterKeyError, « no master key is set »). Pas la mémoire (779 Mio sur 1,5 Gio, jamais tué).
- Réparation, méthode officielle (docs.litellm.ai/docs/tutorials/claude_code_max_subscription) : LITELLM_MASTER_KEY
  générée une fois sur le VPS (~/.config/empire/passage-litellm.env, 0600, jamais dans Git ni dans le journal), lue par
  le compose ; l'appelant la donne dans l'en-tête x-litellm-api-key, son jeton OAuth reste dans Authorization et part tel
  quel chez Anthropic. Claude Code du VPS reçoit cet en-tête par env.ANTHROPIC_CUSTOM_HEADERS (posé et retiré avec
  ANTHROPIC_BASE_URL, autres lignes d'en-têtes gardées). Essais du rôle (cache, passage direct) et preuve envoient l'en-tête.
- Reste à suivre (autre module, pas touché : un seul module à la fois) : holmes_garde envoie encore la clé
  « proxy-passage-sans-cle » vers la route GLM du proxy, refusée maintenant ; à brancher sur la clé quand HolmesGPT passe.
