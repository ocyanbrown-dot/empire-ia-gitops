# Erreurs connues : rôle hermes_plugins (PrefectHQ/prefect + plugin Hermes empire-garde-sortie, ADR 0013)

Base d'erreurs connues (Known Error Database, ITIL 4), [R-15]. Rôle antérieur à [R-15] (ci/regles/roles_avant_r15.txt) ;
sa base est créée ici, au premier passage post-[R-15], avant de repointer l'API Prefect sur le maillage (liaison #1027).
Une ligne par panne qui peut nous toucher.

- Version figée : roles/hermes_plugins/defaults/main.yml (hermes_plugins_prefect = binaire du rôle prefect_worker,
  Prefect 3.9.x) ; plugin empire-garde-sortie figé par roles/hermes_plugins/files/empire-garde-sortie/.
- Lu le : 31/12 23:55 ET, par : session GitOps (Claude).
- Sources lues : code et commentaires du rôle (tasks/main.yml, defaults/main.yml, files/canari/flow_canari_garde.py,
  files/empire-garde-sortie/), ADR 0013 (t_bd847f56), et l'investigation live de la liaison Prefect du 31/12 (tunnel
  autossh orphelin prefect-vers-tour sur le VPS, host_vars/vps.yml). Pas de recherche exhaustive d'issues GitHub pour ce
  repoint d'adresse : les lignes viennent du rôle lui-même et de cet incident ; à compléter (notes de version Prefect,
  issues) avant la prochaine montée de version du plugin ou du flow.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Le déploiement horaire `garde-kanban-canari/horaire` et l'enregistrement du plugin joignaient l'API Prefect par `http://127.0.0.1:4200/api` | Sur le VPS (où le flow est en file `vps`), `127.0.0.1:4200` n'est pas le serveur : c'est le tunnel autossh orphelin `prefect-vers-tour`. Tunnel tombé = déploiement injoignable ou visant le vide | toutes avant liaison #1027 | oui : Hermes et ce canari tournent sur le VPS | 4 | 3 | 4 (silencieux : l'ancien canari restait vert tant que le tunnel tenait) | `hermes_plugins_api: {{ prefect_api_maillage }}` → `http://100.64.0.2:4200/api`, relais tailscale serve (rôle maillage_serve), la même adresse de partout, sans tunnel | sonde Gatus `garde-final-kanban` (rôle gatus_preuves) rouge si le déploiement horaire ne produit plus | investigation liaison 31/12, host_vars/vps.yml, #1027 |
| 2 | Un changement du plugin `empire-garde-sortie` n'est pas pris en compte | Hermes charge le plugin au DÉMARRAGE (plugins.enabled de config.yaml) : un `copy` du fichier ne redémarre pas le gateway | toutes | oui, mais atténué : le canari horaire recharge les plugins à chaque passage | 2 | 3 | 3 | canari horaire `garde-kanban-canari` qui recharge les plugins chaque heure (defaults hermes_plugins_deployment) | sonde `garde-final-kanban` rouge si la branche platform=kanban ne réécrit plus le faux « Fait. » | commentaire tasks/main.yml (ADR 0013), lu le 31/12 |
| 3 | Le déploiement perd son entrypoint (`flow_canari_garde.py:garde_kanban_canari`) | Si le dossier du canari change de chemin, l'entrypoint enregistré dans Prefect ne résout plus le flow : l'exécution horaire échoue au chargement | toutes | oui si on déplace `hermes_plugins_canari_dossier` | 3 | 2 | 2 (documenté) | dossier gardé identique à l'avant-dépôt (`~/empire-ia/vole/evaluateurs-traces`) « pour que l'entrypoint ne change pas » (defaults) | sonde `garde-final-kanban` rouge ; état du flow run `Failed`/`Crashed` au chargement | commentaire defaults/main.yml, lu le 31/12 |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
