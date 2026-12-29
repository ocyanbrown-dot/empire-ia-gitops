### porte-embeddings : délai du moteur capable dimensionné sur un vrai gros lot (panne #4, #455)

- FOCUS point 6 (module 195 embeddings vers EN SERVICE ; débloque les fondateurs qui en dépendent, Honcho #3 et Graphiti #364).
- Panne #4 (docs/erreurs_connues/embeddings_nomic.md, vécue le 28/12) : le délai par déploiement de 10 s de la porte était trop court pour un lot de réconciliation (~98 textes) ; le lot échouait en litellm.Timeout 408 sur TOUS les moteurs et la réconciliation de Honcho ne se résorbait jamais (failed > 0 bloqué).
- Correctif : le moteur CAPABLE (.3, portable_linux, poids 8) passe à timeout 120 (= request_timeout) ; les trois étriqués gardent 10 s (fast-fail → eject par allowed_fails:1 + cooldown 180 s, le lot retombe via num_retries:6 sur le capable). Le commentaire du bloc, qui affirmait l'inverse (périmé avant la panne #4), est corrigé.
- Déployé en direct le 28/12 (Job Version 9, deployment 3ac0fc68 « completed successfully ») : porte Claude :4000 modifiée in-place (jamais tombée), embed-router nouvelle alloc saine (sonde vrai-vecteur verte). Dépôt == live rétabli.
