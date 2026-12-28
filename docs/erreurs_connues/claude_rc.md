# Erreurs connues : Claude Code Remote Control en job Nomad (anthropics/claude-code)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT le passage du job claude-rc
(nomad/jobs/claude-rc.nomad.hcl), selon docs/RAPPELS.md [R-15].

- Version figée : 2.1.337 (locals du job, somme SHA-256 du manifest.json de la release, linux-x64)
- Lu le : 19/12 10:15 PM ET, par : session remote-control-nomad (Claude)
- Sources lues :
  - doc officielle : code.claude.com/docs/en/remote-control (options, limites, dépannage) et /docs/en/authentication
  - aide de la commande : `claude remote-control --help` (2.1.337)
  - écran réel de l'hôte de la tour (tmux claude-rc, 19/12 9:50 PM ET) et garde du VPS (~/.local/bin/claude-rc-garde.sh)
  - docs/erreurs_connues/nomad.md (raw_exec, gabarits, variables)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | « Workspace not trusted » : l'hôte sort au démarrage sans terminal | sans terminal, la question « Trust <dossier>? » ne peut être posée ; le dossier personnel ne garde jamais la confiance (« trust lasts for this run only and is not saved ») | toutes | oui : Nomad lance sans terminal, et la tour tournait dans ~ | 5 | 5 | 2 | dossier de travail ~/sessions, confiance enregistrée dans ~/.claude.json (hasTrustDialogAccepted) avant le lancement | tests/test_claude_rc_nomad.py (dossier ~/sessions et confiance) | doc remote-control, « Workspace not trusted » ; écran de la tour |
| 2 | « Enable Remote Control? (y/n) » bloque le premier démarrage d'une machine neuve | confirmation unique, gardée dans ~/.claude.json (remoteDialogSeen) | toutes | oui : l'allocation peut tomber sur une machine qui ne l'a jamais vue | 4 | 4 | 2 | remoteDialogSeen posé à vrai par lancer.sh avant le départ | tests/test_claude_rc_nomad.py | doc remote-control ; garde du VPS (répondait y à la main) |
| 3 | « Remote Control requires claude.ai subscription auth » ou « only available when using Claude via api.anthropic.com » | ANTHROPIC_AUTH_TOKEN et ANTHROPIC_BASE_URL posés dans chaque tâche par la route naturelle (PR 642) | toutes | oui : le bloc passerelle est obligatoire dans chaque tâche | 5 | 5 | 3 | `env -u ANTHROPIC_BASE_URL -u ANTHROPIC_AUTH_TOKEN` sur le seul processus claude | tests/test_claude_rc_nomad.py | doc remote-control et authentication |
| 4 | jeton setup-token refusé (« These tokens can't establish Remote Control sessions ») | CLAUDE_CODE_OAUTH_TOKEN n'ouvre que l'inférence | toutes | oui si on prenait le jeton longue durée | 4 | 3 | 2 | le jeton rangé est le fichier .credentials.json de la connexion claude.ai complète (variable nomad/jobs/claude-rc) | tests/test_claude_rc_nomad.py (aucun CLAUDE_CODE_OAUTH_TOKEN) | doc authentication |
| 5 | « The program file this Remote Control started from is gone » | la mise à jour automatique retire la version en cours | toutes | oui sans réglage | 3 | 3 | 3 | binaire de l'artifact Nomad, DISABLE_AUTOUPDATER=1 | tests/test_claude_rc_nomad.py | doc remote-control, dépannage |
| 6 | « Remote Control requires feature-flag evaluation » | CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC, CLAUDE_CODE_DISABLE_FEATURE_FLAGS ou DISABLE_GROWTHBOOK posés | toutes | non tant que le job ne les pose pas | 4 | 1 | 2 | aucune de ces variables dans le job | tests/test_claude_rc_nomad.py | doc remote-control, dépannage |
| 7 | jeton rafraîchi perdu : l'allocation suivante repart d'un jeton périmé et demande une connexion | Claude Code réécrit .credentials.json sur la machine ; la variable Nomad garde l'ancien | toutes | oui : sans retour, chaque replacement reprend le jeton d'origine | 5 | 3 | 4 | tâche « jeton » : rend le fichier à la variable (API des tâches) s'il a changé | tests/test_claude_rc_nomad.py | doc authentication (stockage Linux 0600) |
| 8 | l'hôte sort après environ 10 min de réseau coupé | comportement documenté du mode serveur | toutes | oui (maillage ou Internet coupé) | 3 | 2 | 2 | restart et reschedule illimité du groupe : Nomad relance | aucun encore | doc remote-control, limites |
| 9 | gabarit rendu à root, illisible par godadmin en 0600 | raw_exec : les fichiers rendus appartiennent à l'agent | 2.1.1 | oui pour le jeton | 4 | 5 | 2 | uid et gid 1000 sur le gabarit du jeton | tests/test_claude_rc_nomad.py | nomad.md, commentaire de prefect-worker |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 19/12 10:40 PM ET | passage en pilote exec : tâche claude-rc en échec trois fois (« NOMAD_SECRETS_DIR: unbound variable »), job arrêté environ 3 min | exec lance en gid 0 (root) ; le retour en godadmin:godadmin par sudo --preserve-env est refusé par le sudoers (« preserving the entire environment is not supported ») et l'environnement de la tâche était perdu | lancer.sh passe l'environnement en arguments de env (env -0) ; nomad.md lignes 28 et 29 ; tests/test_claude_rc_nomad.py::test_pilote_exec_limites_dures |
| 19/12 10:43 PM ET | capacité de 32 sessions au-dessus de la mémoire de la tâche (2 Gio, memory.max dur sous exec) | environ 270 Mo par session et 300 Mo pour l'hôte | --capacity 6 ; mesuré : « Capacity: 1/6 », memory.current 547 Mio au départ |
| 26/12 1:04 PM ET | l'hôte Remote Control sort en code 0 au démarrage et le job meurt : le dossier temporaire des sessions était un lien symbolique (/tmp/claude-$(id -u) vers ~/.cache/claude-tmp, posé par le répartiteur #661) | Claude Code 2.1.337 refuse un dossier temporaire qui est un lien et sort en code 0 (succès apparent) ; Nomad croit la tâche finie et ne redémarre pas | CLAUDE_CODE_TMPDIR="$HOME/travail/claude-tmp", un vrai dossier 0700 sous ~/travail (NFSv4, partagé), créé par install -d ; le lien n'est plus posé ; nomad/jobs/claude-rc.nomad.hcl, tests/test_claude_rc_nomad.py::test_tmpdir_vrai_dossier_nfs_pas_un_lien |
