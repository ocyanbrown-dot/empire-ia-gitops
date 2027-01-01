## Actionneur indépendant du cerveau v2 : la VRAIE horloge (job Nomad sur le VPS), le veilleur st2 était inopérant — FOCUS point 2

Refs #1035.

**Squelette (FOCUS point 2 [F-02]) : la remédiation d'une panne à l'exécution ne dépend plus du cerveau, et elle
FONCTIONNE vraiment.** Le moteur d'actionneurs du pack StackStorm `empire` (règle `empire.remediation` → action
`remedier_unite`) est prouvé — 1717 exécutions « succeeded » du 17 au 23/12 — mais son seul déclencheur était Hermès
(gestes sur le bus NATS `empire.gestes.>`). Hermès dormant → moteur dormant depuis le 23/12.

**Pourquoi la PR #1036 (veilleur st2 `IntervalTimer`) était INOPERANTE (leçon racine, `docs/erreurs_connues/stackstorm_pack.md`) :**
la clé ssh de st2 vers le VPS est une **commande forcée** (`authorized_keys` : `restrict,command="~/empire-ia/vole/st2/remedier_unite.sh"`).
Quoi que st2 envoie, le VPS n'exécute QUE ce gardien, qui prend le dernier mot de `$SSH_ORIGINAL_COMMAND`, valide
`*.service`, refuse les unités protégées, fait reset-failed+restart et imprime `REGLE <typ>` / `refus: nom invalide`.
L'action `remote-shell-script` échouait de plus au transfert SFTP. **st2 ne peut donc PAS lister `systemctl --user --failed`
du VPS** — il ne sait remédier qu'UNE unité nommée. Ses exécutions échouaient (rc 3) toutes les 5 min. La règle
`empire.veille_unites` est **désactivée** (`enabled: false`) ; ses fichiers restent inertes (à retirer quand le pack aura
une étape de purge — `copy`/`register-all` n'enlève rien en live).

**Le bon mécanisme — le scan doit tourner SUR le VPS :** nouveau job Nomad `nomad/jobs/veilleur-unites.nomad.hcl`
(`batch` + `periodic`, toutes les 10 min, épinglé au nœud `vps`, `raw_exec` `user=godadmin`,
`XDG_RUNTIME_DIR=/run/user/1000`, linger=yes — vérifié en direct que `systemctl --user` y répond). Chaque passage :
- **MONITOR** : liste `systemctl --user --failed` du VPS (ces pannes d'unités `--user` sont invisibles de toute la ruche,
  seul Hermès les voyait) et les expose dans le textfile node_exporter (`empire_veilleur_*`).
- **EXECUTE** : re-injecte chaque unité non protégée, non masquée, au webhook `empire.remediation` **prouvé** (exactement
  le contrat du scanner VPS `remediation_runbooks.py` : `{unite, cause}`) ; la commande forcée fait le reset-failed+restart.
  Rien de maison côté exécution : c'est le moteur officiel #31 qui agit, sans le cerveau.
- **CANARI bout en bout, chaque passage** : une unité `--user` jetable (`empire-veilleur-canari.service`) est démarrée,
  tuée (→ `failed`), re-injectée et doit redevenir **active** par la même chaîne, pendant qu'Hermès dort →
  `empire_veilleur_canari_ok 1`. Puis nettoyée (aucune trace).

**Sûreté (invariants vérifiés en direct) :** une pause VOULUE est `inactive/dead`, jamais `failed` → ne toucher que
`failed` ne réveille jamais une pause. Le veilleur saute en plus les unités **protégées** (mêmes familles que la commande
forcée : `hermes-gateway*`, `ingestion-*`, `conscience-empire*`, `execution-empire*`) et les unités **masquées** (éteintes
volontairement). La commande forcée du VPS reste le garde-fou d'exécution (refuse les protégées et tout nom non `*.service`).
Réversible : arrêter le job Nomad suffit.

**Relevé :** `empire_veilleur.prom` est pré-créé godadmin par le rôle `node_exporter` (dossier à root, écriture EN PLACE
avec `>`, comme trufflehog/trivy — un `mv` échouait en « Permission denied », voir `docs/erreurs_connues/node_exporter.md`).
Aucun secret dans Git : la clé St2-Api-Key est lue dans `~/empire-ia/secrets/st2_api_key` (chmod 600, godadmin).
