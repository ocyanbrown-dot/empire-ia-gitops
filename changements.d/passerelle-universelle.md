## 01/01 : session route naturelle, bloc passerelle rendu quasi universel sur les tâches Nomad (FOCUS point 6)

Sert [F-06] (tous les modules EN SERVICE : la route naturelle, fiche 588, ne peut être EN SERVICE que si TOUTE tâche
Nomad porte le bloc passerelle) et, à travers lui, [F-03] (le travail des agents part dans le cloud d'Anthropic par la
passerelle, pas en direct) et [F-01] (la passerelle est la porte par laquelle Hermes et les modules parlent aux modèles).

Constat mesuré sur origin/main : 93 fichiers de nomad/jobs, 147 tâches, 58 portaient déjà le bloc, **88 le manquaient**.
Le garde tests/test_route_naturelle.py::test_chaque_tache_recoit_jeton_et_variables était donc ROUGE. Certains modules
récents (stackstorm, honcho, langfuse, agentgateway, ollama-embed, la plupart des canaris…) étaient branchés « comme si »
mais pas passés par la route naturelle.

- **Mécanisme DRY (le cœur) : ci/passerelle/injecter.py.** Le bloc canonique (identity « passerelle » +
  template secrets/passerelle.env) n'est écrit qu'UNE fois dans le dépôt, dans la tâche de référence
  session-commande.nomad.hcl. L'injecteur l'EXTRAIT de là et l'INJECTE à l'identique dans chaque `task "…" { … }` qui
  ne l'a pas. Idempotent (saute toute tâche qui a déjà `name = "passerelle"`), réversible (git), chaque job reste valide
  (`nomad job validate` : succès sur tous les fichiers touchés). `verifier` sort 1 s'il reste des tâches à injecter, et
  signale à part les « différées » et les « partielles ». Choix justifié : un « include » HCL n'existe pas pour du texte
  vu par le garde (contrôle de texte statique) et re-générer 93 jobs depuis des gabarits serait un chantier à part et
  risqué ; l'injecteur + le garde pytest est le moindre effort robuste, et un nouveau job reçoit le bloc d'une commande.
- **1re vague appliquée : 85 tâches** (sur ~50 fichiers : stackstorm x16, langfuse x7, honcho {database,redis,mcp},
  ollama-embed, litestream, trufflehog, tous les canaris, agentgateway, embed-router, reequilibreur, prefect, changedetection,
  redis-cache, coffre-web, rsshub, vigie-orphelins, veilleur, trivy, registres, sondes…). Vérifié sur la TOTALITÉ des 88
  tâches manquantes : AUCUNE ne posait déjà OPENAI_BASE_URL/ANTHROPIC_BASE_URL/OPENAI_API_KEY/ANTHROPIC_AUTH_TOKEN ;
  l'injection n'écrase donc aucune route LLM existante (les seules configs LLM trouvées sont des noms propres — LLM_DOOR
  du canari montage — ou des `api_base` dans la config YAML de LiteLLM, sans collision avec les 4 variables injectées).
  Garde universel : ROUGE (88 manquantes) → il reste 3 (progression prouvée **88 → 3**).
- **3 tâches non couvertes, à dessein, pour ne casser aucun job live :**
  - honcho:api et honcho:deriver (DIFFERE) — honcho route son modèle par config.toml [llm] (tunnel /claude
    172.20.0.1:15799, PAS la passerelle) et fait primer env > toml (son job le dit, ligne 231). Le risque est dans un
    FICHIER MONTÉ, invisible du HCL : injecter ANTHROPIC_AUTH_TOKEN=<jeton Nomad> enverrait un jeton Nomad à une route
    qui attend la vraie clé → 403 sur un service EN SERVICE. À migrer quand la passerelle servira cette route, après
    vérif live sur la tour (/mnt/hdd/vole/honcho/config.toml). Nommées dans injecter.py (DIFFERE) avec la raison.
  - montage-mpt:montage-mpt (PARTIELLE) — a déjà un bloc passerelle CUSTOM plus ancien, avec une surcharge propre
    `nomadVarExists "nomad/jobs/montage-mpt"` mais SANS les deux lignes BASE_URL standard. L'injecteur add-only ne le
    touche pas (idempotence). À réconcilier à la main en gardant sa surcharge ; hors de cette vague mécanique.
- tests/test_passerelle_injecteur.py : 4 contrôles du mécanisme (bloc de référence complet, injection conforme,
  idempotence, exclusion des portes/différés), rouges sur la base (script absent), verts sur la tête ([F-16]).

Refs #1102
