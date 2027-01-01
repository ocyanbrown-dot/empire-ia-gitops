# Erreurs connues : flux Horizon (registre 336, veille IA sur RSSHub)

Base d'erreurs connues, [R-15]. Le flux vit dans le rôle prefect_worker (docs/erreurs_connues/prefect_worker.md pour le
worker lui-même).

- Version figée : roles/prefect_worker/files/horizon_veille.py (Prefect : roles/prefect_worker/defaults/main.yml)
- Lu le : 01/01/2027 20:40Z, par : Hermes (alertes)
- Sources lues : doc officielle du bloc template de Nomad (env et change_mode noop), prefect/workers/process.py 3.9.8
  (le flux hérite de l'environnement du worker), Prometheus de la tour.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Toutes les routes RSSHub injoignables après un déplacement de RSSHub, alors que RSSHub répond ailleurs | un gabarit Nomad en env = true et change_mode noop réécrit son fichier mais jamais l'environnement de la tâche : le worker garde l'adresse lue à son démarrage | Nomad, toutes (comportement documenté) | oui : 01/01/2027 20:19Z, worker démarré vers 18:50:30Z pendant que l'ancien RSSHub de la tour tournait encore, RSSHub reparti sur portable4 | 3 | 4 | 4 | le flux relit secrets/rsshub.env (NOMAD_SECRETS_DIR) à chaque passe, l'environnement ne sert qu'en repli | tests/test_horizon_adresse_rsshub.py | doc du bloc template de Nomad ; Prometheus, 01/01/2027 |
