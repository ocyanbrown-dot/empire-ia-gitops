## 21/12 16 h ET : la porte LiteLLM et son cache Redis en job Nomad (FOCUS point 3, issue #699)
- Le job porte-litellm remplace le compose « passage » du VPS : mêmes images, mêmes adresses (127.0.0.1:4000 et 6390), mêmes
  réglages, parts de CPU tenues par Nomad. Le compose et ses réglages sortent du rôle passage_litellm.
- Bascule par le rôle : ancien compose arrêté (gardé), variable Nomad posée, porte jugée prête par les mêmes trois essais
  qu'avant (santé, cache, passage direct jusqu'à Anthropic). Sinon l'ancien compose reprend seul, la cause est écrite dans
  etat/passage_oblige_echec.txt et les mêmes réglages ne sont jamais réessayés.
- Le play « passage obligé » joue maintenant après « Jobs Nomad ». Services reclassés encore hors Nomad : 9 devient 8.
