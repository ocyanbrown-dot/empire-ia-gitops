## 2027-01-01 : Sauvegardes any-to-any — copie restic de la tour sur un portable (hors VPS), module 601 (FOCUS point 6)

Aujourd'hui la copie de sauvegarde de la tour vit **uniquement sur le VPS** (restic #268, litestream #269,
pgBackRest #267 vont surtout VPS↔tour). Hive mind [R-33] et copies continues [R-30] : cette copie doit pouvoir vivre
sur **n'importe quel appareil** de la flotte, dont un des 4 portables. Première tranche réelle, décidée GO par Ocyan :
une **2e destination restic tour → portable**, EN PLUS du dépôt VPS, jamais à sa place ([D-45] : copier est permis,
supprimer/altérer une sauvegarde reste interdit ; **zéro perte**, rien n'est retiré).

Construit dans le rôle `restic_sauvegarde` existant (aucun nouveau rôle, aucune nouvelle unité systemd, donc rien à
ajouter hors Nomad) :

- **Découplé et best-effort.** `restic-copie-portable.sh` (posé par le rôle) pousse chaque jour un instantané chiffré,
  relu et daté de `media-out` et `projects` de la tour vers un dépôt restic sur un **portable** (par défaut portable1,
  serveur Nomad toujours allumé [R-29]), via sftp sur le maillage. Il est appelé **en fin** de `restic-sauvegarde.sh`
  avec `|| true` : un portable hors ligne ne peut JAMAIS faire échouer `restic-sauvegarde.service`, ni toucher la
  copie VPS, ni faire descendre le module 268 (EN SERVICE). Battement et état entièrement séparés.
- **Any-to-any.** La cible est `restic_portable_cible` (défaut `empire-ia-portable1`) : changer cette seule variable
  déplace la copie vers n'importe quel autre portable. La copie peut vivre sur n'importe quel appareil.
- **Un seul secret.** Réutilise le même binaire restic, la même clé (sftp restreint par commande forcée dans
  `authorized_keys` du portable) et le même mot de passe que #268 — aucun nouvel outil, aucun nouveau secret. Une copie
  de secours du mot de passe est aussi posée sur le portable (perdre tour ET VPS laisse encore de quoi lire la copie).
- **Ne remplit jamais un portable.** Le dépôt portable n'est créé que si la place suffit : restic mesure lui-même ce
  qu'il écrira (`backup --dry-run`, après déduplication et compression, mesure partagée avec #268) et on compare au
  `df` du portable avec la marge exigée. Place insuffisante → dépôt NON créé, battement rouge avec la raison chiffrée.
- **Non-fatal.** Toute la préparation (`tasks/portable.yml`, clé/known_hosts/dossier/mot de passe/init) est en
  `block`/`rescue` : portable injoignable = on continue sans échec, retenté au passage suivant ; 268 intact.

Vérité mesurée par un vérificateur indépendant (Prometheus/Gatus) : nouvelle sonde externe
`sauvegarde-restic-portable` (heartbeat 26 h), objectif Sloth `slo/restic-portable.yaml` (ajouté à `verite_slo`,
page + ticket), et la sentinelle existante pousse aussi ce battement depuis l'état local
(`restic-portable.etat`) pour que la série reste continûment présente (268 durablement lisible, même méthode).
**Module 601** de la charte (`docs/SLO_MODULES.json`), type cadencé, preuve = sonde présente (installe/démarre/répond)
+ objectif Sloth (travail), `comparaison_marche` remplie (restic incumbent, [D-26] ; Borg/Kopia/rsync écartés).

Réversible : `restic_portable_active: false` retire entièrement la 2e copie, la sauvegarde VPS (#268) restant
strictement inchangée à tout moment.

**Suite (hors de cette PR, trop gros pour une seule) :** étendre l'any-to-any à litestream #269 (2e réplica SQLite
vers un portable) et à pgBackRest #267 ; puis consolider les deux destinations restic (VPS + portable) en une liste
`restic_destinations` bouclée, voire un job Nomad sysbatch unique qui sauvegarde vers les deux à la fois (ce qui
fusionnerait aussi les entrées `hors_nomad_reclasses` de 268).

Refs #1070
