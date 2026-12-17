## Intégration : voie Claude de Hermes, extra_usage = stop (coordinateur 17/12 20:12Z, point 2)

- roles/hermes_config : réglage officiel du plugin claude-subscription-directsdk (NousResearch/hermes-official-plugins,
  README « Extra usage ») posé dans config.yaml : `extra_usage: stop`, `extra_usage_reserve_percent: 98` (règle
  d'Ocyan sur la passation à GLM à 98-99 %). Une requête qui serait facturée est refusée et Hermes passe à GLM.
- Preuve : etat/extra_usage.txt, valeur relue dans config.yaml après écriture.
- HolmesGPT : le proxy d'abonnement officiel de Hermes (hermes proxy, port 8645) ne sert que nous et xai ; Anthropic
  par OAuth y figure comme « future », hors périmètre. Aucun raccord officiel ne branche HolmesGPT sur l'abonnement
  Claude aujourd'hui. Rien de maison ajouté ; décision rapportée au coordinateur.
