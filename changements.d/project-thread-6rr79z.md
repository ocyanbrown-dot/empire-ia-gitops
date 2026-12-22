## 21/12 16 h ET : la porte LiteLLM et son cache Redis en job Nomad (FOCUS point 3, issue #699)
- Le job porte-litellm remplace le compose « passage » du VPS : mêmes images, mêmes adresses (127.0.0.1:4000 et 6390), mêmes
  réglages, parts de CPU tenues par Nomad. Le compose et ses réglages sortent du rôle passage_litellm.
- Bascule par le rôle : ancien compose arrêté (gardé), variable Nomad posée, porte jugée prête par les mêmes trois essais
  qu'avant (santé, cache, passage direct jusqu'à Anthropic). Sinon l'ancien compose reprend seul, la cause est écrite dans
  etat/passage_oblige_echec.txt et les mêmes réglages ne sont jamais réessayés.
- Le rôle soumet son job lui-même (nomad job plan puis run). Services reclassés encore hors Nomad : 9 devient 8.

## 21/12 21 h 30 ET : essai à blanc de la porte LiteLLM avant toute bascule (FOCUS point 3)
- Avant d'arrêter l'ancien compose, le rôle lance une copie du même job (essai-porte-litellm, 127.0.0.1:4401, Redis jetable
  6391, fausses clés Langfuse) à côté de la porte en marche, lui fait passer les trois essais, puis l'efface de Nomad.
- Essai raté ou moins de 2500 Mio libres sur le VPS : rien n'est coupé, la cause est écrite.
