## Horizon : adresse de RSSHub relue à chaque passe (Refs #443, #1077)

FOCUS point 3. Depuis #1080, l'adresse de RSSHub arrive au flux Horizon par l'environnement du worker Prefect. Ce gabarit
est en `change_mode = noop` : Nomad réécrit `secrets/rsshub.env`, mais l'environnement du worker reste figé jusqu'à son
redémarrage. Le 01/01, le worker de la tour a démarré pendant que l'ancien RSSHub tournait encore ; le passage de 20:19Z a
échoué et la sonde `horizon-veille` est passée au rouge.

- `horizon_veille.py` lit d'abord `secrets/rsshub.env`, puis l'environnement en repli. L'adresse utilisée est écrite dans
  le résumé.
- Aucun redémarrage du worker : le flux tire son code du dépôt à chaque passage.
- Test : `tests/test_horizon_adresse_rsshub.py`. Panne notée dans `docs/erreurs_connues/horizon.md`.
