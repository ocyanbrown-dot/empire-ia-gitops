# LiteLLM et Gatus : une coupure de quelques secondes ne les remplace plus

FOCUS point 3. Refs #796. Le 29/12 à 01:50:41Z, Nomad a déclaré le VPS perdu et remplacé `porte-litellm` et `gatus` : cache
Redis vidé (slo-litellm rouge) et alertes déjà connues renvoyées comme nouvelles. Bloc officiel `disconnect` de Nomad
(`lost_after = "10m"`, `replace = false`), comme Langfuse (#833). Déjà posé en direct le 29/12 à 02:20Z (porte-litellm version
8, gatus version 2), mise à jour sur place, aucun conteneur redémarré. Retour : `nomad job revert porte-litellm 7` et
`nomad job revert gatus 1`. Effet sur une vraie coupure : pas encore observé.
