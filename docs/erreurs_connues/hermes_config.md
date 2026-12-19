# Erreurs connues : rôle hermes_config (NousResearch/hermes-agent, config.yaml de Hermes)

Base d'erreurs connues, [R-15]. Écrite le 19/12 avant d'ajouter la plateforme webhook de Hermes (route « alertes »,
lot squelette 8), avec les pannes déjà rencontrées par ce rôle le 17/12.

- Version figée : celle installée sur le VPS (~/.hermes/hermes-agent, mise à jour par Hermes lui-même) ; aucune
  version figée par ce rôle, qui n'écrit que config.yaml, ~/.hermes/.env et SOUL.md.
- Lu le : 19/12 01:20 ET, par : session squelette (Claude)
- Sources lues :
  - code de Hermes sur le VPS : gateway/platforms/webhook.py, webhook_filters.py, webhook_coalesce.py,
    gateway/config_env.py, gateway/config_loader.py, run_platform_reconcile.py, approval/floors.py
  - issues : gh api search/issues « repo:NousResearch/hermes-agent webhook is:issue » (1 079, 8 titres lus) ;
    « repo:NousResearch/hermes-agent "config.yaml" env expand OR "${" is:issue » (3 000, 6 titres lus). Titres
    seulement : à confirmer par la lecture des issues.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | kanban.max_spawn ignoré, plafonds gardés | une valeur texte est lue comme non fiable par le répartiteur | toutes | oui : un modèle Jinja rend du texte | 4 | 3 | 4 | max_spawn écrit en entier littéral (0), jamais par modèle | ci/verifs.sh (PAUSE_KANBAN_OK) | lu dans le code, 17/12 |
| 2 | Une clé retirée de hermes_reglages reste dans config.yaml | combine(recursive) n'efface pas | notre code | oui : une relance par retrait de ligne garderait la pause | 4 | 3 | 4 | relance en écrivant la valeur (max_spawn: 1, deny: []), jamais en retirant la ligne | ci/verifs.sh (PAUSE_KANBAN_OK) | docs/RAPPELS.md [R-04] |
| 3 | Route webhook statique sans secret : l'adaptateur webhook ne démarre pas | « HMAC secret is missing » au connect | toutes | oui si ${HERMES_WEBHOOK_ALERTES} manque dans ~/.hermes/.env | 3 | 2 | 2 | secret généré par ce rôle et écrit dans .env avant config.yaml | tests/test_alertes_hermes.py::test_route_webhook_de_hermes | webhook.py (route.get("secret", global)) |
| 4 | Webhook ouvert sur toutes les interfaces | host absent = toutes les adresses (IPv4 et IPv6) | toutes | oui : le VPS a une adresse publique | 5 | 2 | 3 | host = adresse du maillage du VPS | tests/test_alertes_hermes.py::test_route_webhook_de_hermes | webhook.py (DEFAULT_HOST None) |
| 5 | Une variable d'environnement écrase la valeur de config.yaml | .env passe avant config.yaml | ouvertes | non pour la route : son secret est une clé à part (HERMES_WEBHOOK_ALERTES), pas WEBHOOK_SECRET | 3 | 2 | 4 | nom de variable propre à la route | à écrire | #163549, #160556 (titres) |
| 6 | Une livraison refusée pour conflit d'admission répond 503, l'expéditeur réessaie sans fin | admission_conflict renvoyé comme réessayable | ouverte | oui : Alertmanager réessaie un webhook en échec | 2 | 2 | 3 | regroupement par groupKey et repeat_interval 24 h côté Alertmanager | à écrire | #172591 (titre) |
| 7 | Les passages lancés par webhook n'ont pas l'index des skills | toolset skills absent de la route | ouverte | oui : la consigne cite systematic-debugging | 2 | 3 | 3 | aucun : la consigne dit la méthode en clair | à écrire | #156206 (titre) |
| 8 | Un plugin s'active seul à la mise à jour de Hermes, la comparaison des plugins échoue | entrée du catalogue « default: true » installée et activée à hermes update (doc plugin-catalog.md, champ default) | toutes | oui : google, hermes-mobile-app-connector, qqbot et weixin sont arrivés ainsi (_default_plugins_installed de config.yaml) | 2 | 3 | 2 | l'échec nomme le plugin ; l'ajouter à hermes_plugins_actifs s'il est official ou verified, sinon le désactiver avec le oui d'Ocyan | tests/test_hermes_plugins_catalogue.py | plugin-catalog.md de Hermes (lu sur le VPS le 19/12) |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 17/12 | Hermes lançait encore des sessions cloud malgré max_spawn 0 | heartbeat-ame lançait `claude --cloud` lui-même, hors du répartiteur | approvals.deny (lot 7), ci/verifs.sh |
