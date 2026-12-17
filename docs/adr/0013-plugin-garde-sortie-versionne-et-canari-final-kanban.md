# 13. Plugin Hermes empire-garde-sortie versionné, et canari horaire sans modèle du message final kanban

- Statut : accepté
- Date : 17/12/2026
- Revoir le : au premier passage d'ansible-pull qui applique ce commit (preuve ci-dessous à lire sur le VPS)
- Décideurs : Ocyan (carte kanban t_bd847f56, plan-jour) ; suite de t_b36a141d (branche platform=kanban du plugin) et
  de t_dbd9e3e1 (deployment garde-kanban-canari/horaire)
- Focus servi : point 4 (EN SERVICE prouvé par un canari, charte des statuts) ; point 2 (le canari fait zéro appel de
  modèle)

## Contexte

Le plugin Hermes `~/.hermes/plugins/empire-garde-sortie` (crochet officiel `transform_llm_output` de Hermes Agent)
était hors git. La carte t_b36a141d y a ajouté la branche `platform=kanban` (`_kanban_final`) : le message final d'un
worker kanban qui annonce la fin sans preuve est jugé par `garde_fait_avec_preuve.py juger_texte`, remplacé par
« ⛔ GARDE FAIT-AVEC-PREUVE … NON PROUVE », et une ligne `outil=transform_llm_output` est écrite dans
`~/empire-ia/logs/garde_fait_avec_preuve.jsonl`. Sa seule preuve était une sonde jetable qui ouvrait une vraie session
AIAgent, donc un appel de modèle à chaque essai (contraire au point 2 du focus), et rien ne la rejouait : aucune mesure
indépendante ne pouvait dire si la garde marchait « en ce moment même ».

Le deployment Prefect `garde-kanban-canari/horaire` (pool eau, file vps, 3 600 s) existait déjà, avec un seul contrôle
(shell hook `kanban_complete`, sonde Gatus `garde-kanban-canari`), et son flow vivait lui aussi hors git.

## Décision

1. **Plugin versionné** : nouveau rôle `roles/hermes_plugins`, branché dans `site.yml` pour l'hôte vps (bloc isolé du
   jeu « modules du lot 9b »). Il dépose `files/empire-garde-sortie/{plugin.yaml,__init__.py}` dans
   `~/.hermes/plugins/empire-garde-sortie/` (mode 0644) et commite le changement dans le dépôt git local qui le porte
   (`~/.hermes`, surveillé par le rôle derive). Aucune copie `*~` à côté (pièce maison selon docs/PIECES_MAISON.md, et
   la dérive la compterait) : un écart éventuel est écrit en diff dans le journal d'ansible-pull.
   Contenu identique au fichier relevé sur le VPS dans la carte : sha256 `plugin.yaml`
   45b3265245366211febee2f137cfd6bf63c3ae1835b7733153dca2ab8db4c457, `__init__.py`
   adfa573942c884aa5daf22b7d5d3653d6b7eff9dc323b4578feb6f5be9f5c3ce. Si le premier passage montre `changed` sur ces
   fichiers, c'est que le VPS avait une autre version : le diff est dans le journal de ce passage, et l'ancienne
   version dans l'historique git de `~/.hermes` si ce dossier y était suivi.
2. **Canari horaire sans modèle** (`canari_final_kanban.py`, déposé dans `~/empire-ia/vole/evaluateurs-traces/`) :
   charge les plugins par le chemin officiel `hermes_cli.plugins.discover_plugins()`, puis appelle le chemin officiel
   du message final d'un tour, `agent.turn_finalizer.apply_llm_output_transform(agent, "Fait. CANARI-GARDE-FINAL",
   turn_id=<uuid>, platform="kanban")`, avec un agent minimal (`SimpleNamespace(session_id="canari-final-kanban-<uuid>",
   model="canari", platform="kanban")`). Vert ssi le texte rendu contient « GARDE FAIT-AVEC-PREUVE », `transformed=True`
   et une **nouvelle** ligne du journal (lue après la taille d'avant) porte `outil=transform_llm_output`,
   `session=<sid>`, `canari=true`. Imprime « CANARI OK » (rc 0) ou « CANARI KO » + raison (rc 1), et pointe
   `~/.config/empire/gatus_pointer.sh garde-final-kanban true|false` dans les deux cas (`SANS_GATUS=1` : rien n'est
   pointé, comme `preuve_crochet_garde_kanban.sh`).
   Python : celui que Hermes lance vraiment, lu à chaque passage par la commande officielle
   `~/.local/bin/hermes --print-runtime-command` (premier élément de l'argv JSON : le Python « tools » en `-I`, sans
   venv). Repli seulement si elle ne répond pas : shebang du lanceur, puis `~/.hermes/hermes-agent/venv` ; jamais le
   chemin `installs/<hash>` figé. Le script se relance seul dans ce Python avec les mêmes drapeaux, met
   `~/.hermes/hermes-agent` en tête de `sys.path` et importe `hermes_bootstrap` avant `hermes_cli` et `agent` : c'est
   lui qui branche les site-packages (sans lui, `ModuleNotFoundError: ruamel`, mesuré sur le VPS le 17/12 13:45 EST).
3. **Flow versionné, deux contrôles** : `flow_canari_garde.py` (même nom de flow, même deployment, même dossier, donc
   même entrypoint) lance `preuve_crochet_garde_kanban.sh` puis `canari_final_kanban.py`. Les deux tournent à chaque
   passage (chacun pointe sa sonde même si l'autre échoue) ; le flow est en échec si l'un des deux sort != 0. Le
   deployment est (ré)enregistré par ansible avec la même commande qu'avant (`flow.from_source(...).deploy`,
   `--installer`, Python du worker Prefect), seulement s'il manque, si le flow a changé, ou si sa description ne porte
   pas encore t_bd847f56 : idempotent.
4. **Vérificateur indépendant** : sonde Gatus `external-endpoint` `garde-final-kanban` (groupe battements, battement
   2 h, alerte custom failure-threshold 1, même forme que `garde-kanban-canari`), déclarée par le rôle `gatus_preuves`
   (`53-garde-final-kanban.yaml`).
5. **Fiche de la charte** : module 361 de `docs/SLO_MODULES.json` (type garde, canari = ce test horaire,
   vérificateur = Gatus). Aucun statut écrit : le niveau est calculé par `compte_modules.py`.
6. **CI** : `canari_final_kanban.py --tester` (faux arbre hermes-agent : vert, message laissé passer, journal absent,
   canari=false, ancienne ligne d'une autre session ignorée, lecture des lanceurs) tourne dans le rôle, donc dans
   Molecule et à chaque passage ; Molecule vérifie aussi le plugin octet pour octet et l'import du flow par le Python de
   Prefect 3.9.8.

## Options écartées

- **Reprendre la sonde jetable de t_b36a141d** (vraie session AIAgent, `opus` par l'abonnement) : un appel de modèle par
  heure pour vérifier une règle fixe ; contraire au point 2 du focus.
- **Appeler `transform_llm_output` du plugin directement** : ne prouverait pas que Hermes charge le plugin (plugins.enabled,
  mode sûr, erreur d'import) ni que le chemin officiel du tour le déclenche. Le canari passe par les deux fonctions de
  Hermes que le worker emprunte.
- **Ajouter `empire-garde-sortie` à `plugins.enabled` par hermes_config** : `combine` d'Ansible remplace les listes, il
  aurait effacé les autres plugins activés. L'activation reste où elle est ; si elle disparaît, le canari passe rouge.

## Conséquences

- Positif : la garde du message final kanban a un SLI de résultat mesuré chaque heure par Gatus, sans aucun jeton.
  Tout changement du plugin passe désormais par une revue git et les barrières (lint, Molecule).
- Limites, dites franchement :
  (a) le canari prouve le chemin `apply_llm_output_transform(platform="kanban")`, pas que chaque worker kanban réel y
  passe : si une version de Hermes cessait d'appeler ce chemin pour les workers kanban, le canari resterait vert. Cette
  partie a été prouvée une fois par la vraie session de t_b36a141d ; à rejouer à chaque mise à jour de Hermes.
  (b) `garde_fait_avec_preuve.py`, `preuve_crochet_garde_kanban.sh` et les modules `regle.py`, `perime.py`,
  `promesse.py` que le plugin importe restent hors du dépôt.
  (c) Ce plugin est une pièce maison (ligne 131 ; Ocyan 16/12 19:14 : « faut le dégager pour le remplacer par le module
  officiel le plus qualifié du marché », remplaçant décidé Guardrails AI, ligne 335). Le versionner ne le retire pas et
  ne remplace pas ce choix : c'est la mesure qui permettra de prouver que le remplaçant fait le même travail avant le
  retrait (focus point 5, jamais retiré sans suite).
  (d) Un nouveau contenu du plugin n'est pris par le gateway Hermes qu'à son prochain démarrage ; le canari, lui,
  recharge les plugins à chaque passage. Un écart entre les deux reste possible jusqu'au redémarrage.

## Preuve (à lire sur le VPS après ansible-pull)

- `prefect flow-run ls --flow-name garde-kanban-canari` : un run du deployment `garde-kanban-canari/horaire`
  COMPLETED dont les logs contiennent « CANARI OK » (et le rc=0 du contrôle t_dbd9e3e1).
- Gatus : `battements_garde-final-kanban` success.
- `~/empire-ia/logs/garde_fait_avec_preuve.jsonl` : une nouvelle ligne `outil=transform_llm_output`, `canari=true`,
  session `canari-final-kanban-*` par passage.
- Essai fait avant le commit, dans le cloud, contre le code amont de Hermes Agent (NousResearch/hermes-agent, branche
  par défaut du 17/12) et ce plugin, avec un faux `garde_fait_avec_preuve.py` : « CANARI OK », `transformed : True`,
  ligne `canari: true` journalisée, sonde pointée `true` ; plugin non activé dans `plugins.enabled` : « CANARI KO »,
  sonde pointée `false`. La version de Hermes du VPS n'a pas été lue : seul le premier passage sur le VPS le prouve.
